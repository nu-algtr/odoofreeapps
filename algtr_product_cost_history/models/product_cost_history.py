import io
import logging
from collections import defaultdict
from datetime import datetime, timedelta

import xlsxwriter

from odoo import api, fields, models
from odoo.exceptions import AccessError, UserError
from odoo.tools import float_compare, float_round

_logger = logging.getLogger(__name__)

PARAM_LAST_ID = 'algtr_product_cost_history.backfill_last_id'
PARAM_UNTIL_ID = 'algtr_product_cost_history.backfill_until_id'
PARAM_DATE = 'algtr_product_cost_history.backfill_date'
BACKFILL_BATCH = 200


class ProductCostHistory(models.Model):
    """One line per change of the cost of a product or a lot.

    Lines are written at the moment ``standard_price`` changes, whoever or
    whatever changes it, so they always match the cost Odoo really used.
    Changes older than the app are rebuilt once, see :meth:`_backfill_products`.
    """
    _name = 'product.cost.history'
    _description = 'Product Cost History'
    _order = 'date desc, id desc'
    _rec_name = 'product_id'

    date = fields.Datetime('Changed On', required=True, readonly=True, index=True)
    date_end = fields.Datetime(
        'In Force Until', readonly=True,
        help='Date of the next change. Empty for the cost in force today.')
    product_id = fields.Many2one(
        'product.product', 'Product', required=True, readonly=True, index=True, ondelete='cascade')
    product_tmpl_id = fields.Many2one(
        related='product_id.product_tmpl_id', string='Product Template', store=True)
    categ_id = fields.Many2one(related='product_id.categ_id', string='Product Category', store=True)
    lot_id = fields.Many2one(
        'stock.lot', 'Lot/Serial Number', readonly=True, index='btree_not_null', ondelete='cascade')
    company_id = fields.Many2one(
        'res.company', 'Company', required=True, readonly=True, index=True, ondelete='cascade')
    currency_id = fields.Many2one(related='company_id.currency_id')
    old_cost = fields.Float('Previous Cost', digits='Product Price', readonly=True, aggregator='avg')
    new_cost = fields.Float('New Cost', digits='Product Price', readonly=True, aggregator='avg')
    cost_change = fields.Float(
        'Change', digits='Product Price', compute='_compute_change', store=True, precompute=True)
    change_percent = fields.Float(
        'Change (%)', compute='_compute_change', store=True, precompute=True, aggregator='avg',
        help='Empty when there was no previous cost to compare with.')
    source = fields.Selection([
        ('opening', 'Opening Cost'),
        ('manual', 'Manual Change'),
        ('move', 'Stock Move'),
        ('revaluation', 'Valuation Update'),
        ('recompute', 'Recalculation'),
    ], string='Reason', required=True, readonly=True,
        help='Opening Cost: first known cost.\n'
             'Manual Change: the cost was set on the product or lot.\n'
             'Stock Move: a receipt, delivery or production changed it.\n'
             'Valuation Update: the value of an earlier move changed, for example by a vendor '
             'bill or a landed cost.\n'
             'Recalculation: any other automatic update, such as a new costing method.')
    cost_method = fields.Selection([
        ('standard', 'Standard Price'),
        ('fifo', 'First In First Out (FIFO)'),
        ('average', 'Average Cost (AVCO)'),
    ], string='Costing Method', readonly=True, help='Costing method at the time of the change.')
    move_id = fields.Many2one('stock.move', 'Stock Move', readonly=True, index='btree_not_null', ondelete='set null')
    reference = fields.Char('Reference', readonly=True)
    user_id = fields.Many2one('res.users', 'Changed By', readonly=True)
    is_rebuilt = fields.Boolean(
        'Rebuilt', readonly=True,
        help='The change is older than this app and was calculated from the stock moves and '
             'cost records found when the app was installed.')

    _timeline_idx = models.Index('(product_id, company_id, lot_id, date)')

    @api.depends('old_cost', 'new_cost')
    def _compute_change(self):
        for line in self:
            line.cost_change = line.new_cost - line.old_cost
            line.change_percent = line.cost_change / line.old_cost if line.old_cost else 0.0

    # -------------------------------------------------------------------------
    # Recording
    # -------------------------------------------------------------------------

    @api.model
    def _round_cost(self, cost):
        digits = self.env['decimal.precision'].precision_get('Product Price')
        return float_round(cost or 0.0, precision_digits=digits)

    @api.model
    def _same_cost(self, cost, other):
        digits = self.env['decimal.precision'].precision_get('Product Price')
        return float_compare(cost or 0.0, other or 0.0, precision_digits=digits) == 0

    @api.model
    def _log_changes(self, records, old_costs, new_costs):
        """Record the cost changes of ``records`` in the current company.

        :param records: ``product.product`` or ``stock.lot`` records
        :param dict old_costs: cost before the change, by record id
        :param dict new_costs: cost after the change, by record id
        """
        changed = records.sudo().filtered(
            lambda r: not self._same_cost(old_costs.get(r.id), new_costs.get(r.id)))
        if not changed:
            return
        context = self.env.context
        if context.get('disable_auto_revaluation'):
            # Core sets this key whenever Odoo itself updates the cost.
            source = context.get('cost_history_source') or 'recompute'
        else:
            source = 'manual'
        moves = self.env['stock.move']
        if source in ('move', 'revaluation'):
            moves = moves.sudo().browse(context.get('cost_history_move_ids', ()))
        now = fields.Datetime.now()
        is_lot = records._name == 'stock.lot'

        vals_list = []
        for record in changed:
            product = record.product_id if is_lot else record
            move = moves.filtered(lambda m: m.product_id == product and (
                not is_lot or record in m.move_line_ids.lot_id))[:1]
            vals_list.append({
                'date': now,
                'product_id': product.id,
                'lot_id': record.id if is_lot else False,
                'company_id': self.env.company.id,
                'old_cost': self._round_cost(old_costs.get(record.id)),
                'new_cost': self._round_cost(new_costs.get(record.id)),
                'source': source,
                'cost_method': product.cost_method,
                'move_id': move.id,
                'reference': self._get_move_reference(move),
                'user_id': self.env.uid,
            })
        History = self.sudo()
        History.search([
            ('company_id', '=', self.env.company.id),
            ('date_end', '=', False),
            ('lot_id' if is_lot else 'product_id', 'in', changed.ids),
        ] + ([] if is_lot else [('lot_id', '=', False)])).date_end = now
        History.create(vals_list)

    @api.model
    def _get_move_reference(self, move):
        if not move:
            return False
        reference = move.reference or move.display_name
        if move.origin and move.origin != reference:
            reference = f'{reference} ({move.origin})'
        return reference

    # -------------------------------------------------------------------------
    # History from before the installation
    # -------------------------------------------------------------------------

    @api.model
    def _start_backfill(self):
        """Rebuild a first batch now and leave the rest to the scheduled action."""
        last_product = self.env['product.product'].with_context(active_test=False).search(
            [], order='id desc', limit=1)
        params = self.env['ir.config_parameter'].sudo()
        params.set_param(PARAM_LAST_ID, '0')
        params.set_param(PARAM_UNTIL_ID, str(last_product.id or 0))
        # Rebuilt lines stop just before the first line recorded live.
        params.set_param(PARAM_DATE, fields.Datetime.to_string(fields.Datetime.now()))
        self._backfill_next_batch()
        cron = self.env.ref('algtr_product_cost_history.ir_cron_backfill')
        if self._get_backfill_products(limit=1):
            cron._trigger()
        else:
            cron.active = False

    @api.model
    def _get_backfill_products(self, limit=None):
        params = self.env['ir.config_parameter'].sudo()
        return self.env['product.product'].sudo().with_context(active_test=False).search([
            ('id', '>', int(params.get_param(PARAM_LAST_ID, 0))),
            ('id', '<=', int(params.get_param(PARAM_UNTIL_ID, 0))),
        ], order='id', limit=limit)

    @api.model
    def _backfill_next_batch(self):
        products = self._get_backfill_products(limit=BACKFILL_BATCH)
        if products:
            self._backfill_products(products)
            self.env['ir.config_parameter'].sudo().set_param(PARAM_LAST_ID, str(products[-1].id))
        return len(products)

    @api.model
    def _cron_backfill(self):
        Cron = self.env['ir.cron']
        remaining = len(self._get_backfill_products())
        Cron._commit_progress(remaining=remaining)
        while remaining:
            done = self._backfill_next_batch()
            remaining -= done
            if not done:
                break
            time_left = Cron._commit_progress(done)
            self.env.invalidate_all()
            if not time_left:
                return
        Cron._commit_progress(remaining=0, deactivate=True)

    @api.model
    def _backfill_products(self, products):
        """Rebuild the cost changes older than the app for ``products``.

        Manual changes come from ``product.value``. For average cost products
        the stock moves are replayed as well, the way Odoo calculates the
        average. FIFO costs and automatic lot costs cannot be rebuilt, so they
        start with one opening line.
        """
        until = fields.Datetime.to_datetime(
            self.env['ir.config_parameter'].sudo().get_param(PARAM_DATE)) or fields.Datetime.now()
        vals_list = []
        for company in self.env['res.company'].sudo().search([]):
            company_products = products.sudo().with_company(company).filtered(
                lambda p: not p.company_id or p.company_id == company)
            lots = self.env['stock.lot'].sudo().with_company(company).search([
                ('product_id', 'in', company_products.filtered('lot_valuated').ids),
                ('company_id', 'in', (False, company.id)),
            ])
            values = defaultdict(list)
            for value in self.env['product.value'].sudo().search([
                ('company_id', '=', company.id),
                ('product_id', 'in', company_products.ids),
                ('move_id', '=', False),
                ('date', '<=', until),
            ], order='date, id'):
                values[value.product_id.id, value.lot_id.id].append(value)

            first_lines = {}
            for line in self.sudo().search([
                ('company_id', '=', company.id), ('product_id', 'in', company_products.ids),
            ], order='date, id'):
                first_lines.setdefault((line.product_id.id, line.lot_id.id), line)

            for record in [*company_products, *lots]:
                is_lot = record._name == 'stock.lot'
                product = record.product_id if is_lot else record
                key = (product.id, record.id if is_lot else False)
                first_line = first_lines.get(key)
                # Never rebuild what was already recorded live.
                record_until = first_line.date - timedelta(seconds=1) if first_line else until
                record_values = [v for v in values[key] if v.date <= record_until]
                if not is_lot and product.cost_method == 'average' and not product.lot_valuated:
                    record_changes = self._replay_average(product, record_values, record_until)
                else:
                    record_changes = [self._prepare_value_change(v) for v in record_values]
                final_cost = first_line.old_cost if first_line else record.standard_price
                vals_list += self._prepare_rebuilt_lines(
                    record, company, record_changes, final_cost, record_until,
                    first_line.date if first_line else False)
        self.sudo().create(vals_list)

    @api.model
    def _prepare_value_change(self, value):
        return {
            'date': value.date,
            'new_cost': value.value,
            'source': 'manual',
            'user_id': value.user_id.id,
        }

    @api.model
    def _replay_average(self, product, values, until):
        """Average cost after each move and manual change, oldest first.

        Follows ``product.product._run_average_batch`` in stock_account.
        """
        moves = self.env['stock.move'].sudo().with_company(self.env.company).search([
            ('product_id', '=', product.id),
            ('company_id', '=', product.env.company.id),
            ('state', '=', 'done'),
            ('date', '<=', until),
            '|', '|', ('is_in', '=', True), ('is_out', '=', True), ('is_dropship', '=', True),
        ], order='date, id')
        # At the same date Odoo counts the move first, then the manual change.
        events = sorted(
            [(move.date, 0, move.id, move) for move in moves]
            + [(value.date, 1, value.id, value) for value in values],
            key=lambda event: event[:3])

        changes = []
        quantity = total = cost = 0.0
        for date, is_value, _id, record in events:
            if is_value:
                cost = record.value
                total = cost * quantity
                changes.append(self._prepare_value_change(record))
                continue
            move = record.with_company(product.env.company)
            move_qty = move._get_valued_qty()
            if move.is_in or move.is_dropship:
                move_value = move.value
                if move.is_dropship:
                    move_value = move._get_value(forced_std_price=cost)
                if quantity > 0:
                    total += move_value
                    quantity += move_qty
                    cost = total / quantity if quantity else cost
                else:
                    # Nothing in stock: the average restarts from this receipt.
                    quantity += move_qty
                    cost = move_value / move_qty if move_qty else cost
                    total = cost * quantity
                changes.append({
                    'date': date,
                    'new_cost': cost,
                    'source': 'move',
                    'move_id': move.id,
                    'reference': self._get_move_reference(move),
                })
            if move.is_out or move.is_dropship:
                quantity -= move_qty
                total -= move_qty * cost
        return changes

    @api.model
    def _prepare_rebuilt_lines(self, record, company, changes, final_cost, until, next_date):
        """Turn calculated costs into lines that end exactly on ``final_cost``."""
        is_lot = record._name == 'stock.lot'
        product = record.product_id if is_lot else record
        lines = []
        cost = 0.0

        def add_line(change):
            nonlocal cost
            new_cost = self._round_cost(change['new_cost'])
            if self._same_cost(cost, new_cost):
                return
            date = change['date']
            if date == datetime.min:
                # Core dates the first cost of a product in year 1.
                following = [c['date'] for c in changes if c['date'] != datetime.min]
                date = min([record.create_date or until, until, *following])
            if lines:
                lines[-1]['date_end'] = date
            lines.append({
                'move_id': False,
                'reference': False,
                'user_id': False,
                **change,
                'date': date,
                'date_end': next_date,
                'product_id': product.id,
                'lot_id': record.id if is_lot else False,
                'company_id': company.id,
                'old_cost': cost,
                'new_cost': new_cost,
                'source': change['source'] if lines else 'opening',
                'cost_method': product.cost_method,
                'is_rebuilt': True,
            })
            cost = new_cost

        for change in changes:
            add_line(change)
        # Covers what cannot be rebuilt: FIFO, lots, changes of costing method.
        add_line({'date': until, 'new_cost': final_cost, 'source': 'recompute'})
        return lines

    # -------------------------------------------------------------------------
    # Actions
    # -------------------------------------------------------------------------

    @api.model
    def _get_product_action(self, products):
        action = self.env['ir.actions.act_window']._for_xml_id(
            'algtr_product_cost_history.product_cost_history_action')
        action['domain'] = [('product_id', 'in', products.ids)]
        return action

    def _get_listed_lines(self):
        """Selected lines or, without a selection, every line of the current filter."""
        return self or self.search(self.env.context.get('active_domain') or [])

    def action_open_cost_at_date(self):
        action = self.env['ir.actions.act_window']._for_xml_id(
            'algtr_product_cost_history.product_cost_at_date_action')
        action['context'] = {
            'cost_history_domain': self.env.context.get('active_domain') or [],
        }
        return action

    def action_export_xlsx(self):
        if not self.env.user.has_group('base.group_allow_export'):
            raise AccessError(self.env._("You are not allowed to export data."))
        lines = self._get_listed_lines()
        if not lines:
            raise UserError(self.env._("There are no cost changes to export."))
        attachment = self.env['ir.attachment'].create({
            'name': self.env._("Product Cost History %s.xlsx", fields.Date.context_today(self)),
            'raw': lines._get_xlsx(),
            'mimetype': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            # Without a record, only its creator can read the file.
            'res_model': self._name,
            'res_id': 0,
        })
        return {
            'type': 'ir.actions.act_url',
            'url': f'/web/content/{attachment.id}?download=true',
            'target': 'self',
        }

    @api.autovacuum
    def _gc_exported_files(self):
        self.env['ir.attachment'].sudo().search([
            ('res_model', '=', self._name),
            ('res_id', '=', 0),
            ('create_date', '<', fields.Datetime.now() - timedelta(days=1)),
        ]).unlink()

    def _get_xlsx_columns(self):
        """Label, width, cell format and value of each column."""
        _ = self.env._
        sources = dict(self._fields['source']._description_selection(self.env))
        methods = dict(self._fields['cost_method']._description_selection(self.env))

        def local(date):
            return date and fields.Datetime.context_timestamp(self, date).replace(tzinfo=None)

        return [
            (_("Product"), 36, 'text', lambda l: l.product_id.display_name),
            (_("Product Category"), 24, 'text', lambda l: l.categ_id.display_name),
            (_("Lot/Serial Number"), 18, 'text', lambda l: l.lot_id.name),
            (_("Costing Method"), 24, 'text', lambda l: methods.get(l.cost_method)),
            (_("Changed On"), 18, 'date', lambda l: local(l.date)),
            (_("In Force Until"), 18, 'date', lambda l: local(l.date_end)),
            (_("Previous Cost"), 14, 'cost', lambda l: l.old_cost),
            (_("New Cost"), 14, 'cost', lambda l: l.new_cost),
            (_("Change"), 14, 'cost', lambda l: l.cost_change),
            (_("Change (%)"), 12, 'percent', lambda l: l.change_percent if l.old_cost else None),
            (_("Currency"), 10, 'text', lambda l: l.currency_id.name),
            (_("Reason"), 18, 'text', lambda l: sources.get(l.source)),
            (_("Reference"), 28, 'text', lambda l: l.reference),
            (_("Changed By"), 22, 'text', lambda l: l.user_id.name),
            (_("Company"), 24, 'text', lambda l: l.company_id.name),
        ]

    def _get_xlsx(self):
        digits = self.env['decimal.precision'].precision_get('Product Price')
        cost_format = '#,##0' + ('.' + '0' * digits if digits else '')
        output = io.BytesIO()
        with xlsxwriter.Workbook(output, {'in_memory': True}) as workbook:
            header = workbook.add_format({
                'bold': True, 'bg_color': '#10254A', 'font_color': '#FFFFFF', 'valign': 'vcenter'})
            formats = {
                'text': workbook.add_format(),
                'date': workbook.add_format({'num_format': 'yyyy-mm-dd hh:mm', 'align': 'left'}),
                'cost': workbook.add_format({'num_format': cost_format}),
                'percent': workbook.add_format({'num_format': '0.00%'}),
            }
            sheet = workbook.add_worksheet(self.env._("Cost History")[:31])
            columns = self._get_xlsx_columns()
            for col, (label, width, _kind, _getter) in enumerate(columns):
                sheet.set_column(col, col, width)
                sheet.write_string(0, col, label, header)
            sheet.freeze_panes(1, 1)
            sheet.autofilter(0, 0, len(self), len(columns) - 1)
            for row, line in enumerate(self, start=1):
                for col, (_label, _width, kind, getter) in enumerate(columns):
                    value = getter(line)
                    if value is None or value is False:
                        continue
                    if kind == 'text':
                        # write_string: a name starting with "=" must not become a formula
                        sheet.write_string(row, col, value, formats[kind])
                    elif kind == 'date':
                        sheet.write_datetime(row, col, value, formats[kind])
                    else:
                        sheet.write_number(row, col, value, formats[kind])
        return output.getvalue()
