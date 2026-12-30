from . import models
from . import wizard


def _post_init_hook(env):
    env['product.cost.history']._start_backfill()
