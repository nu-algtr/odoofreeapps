import { registry } from "@web/core/registry";
import { graphView } from "@web/views/graph/graph_view";
import { GraphModel } from "@web/views/graph/graph_model";
import { GraphRenderer } from "@web/views/graph/graph_renderer";

const COSTS = ["new_cost", "old_cost"];

/** A line chart of costs over time, where a cost lasts until the next change. */
function isCostTimeline({ mode, measure, groupBy, fields }) {
    const type = groupBy.length && fields[groupBy[0].fieldName].type;
    return mode === "line" && COSTS.includes(measure) && ["date", "datetime"].includes(type);
}

export class CostHistoryGraphModel extends GraphModel {
    /** Dates without a change get the last known cost instead of zero. */
    _getData(dataPoints, ...args) {
        const data = super._getData(dataPoints, ...args);
        if (!isCostTimeline(this.metaData)) {
            return data;
        }
        for (const dataset of data.datasets) {
            const changes = new Set(
                dataPoints
                    .filter((point) => point.count && dataset.identifiers.has(point.identifier))
                    .map((point) => point.labelIndex)
            );
            let cost = null;
            dataset.data = dataset.data.map((value, index) => {
                cost = changes.has(index) ? value : cost;
                return cost;
            });
            dataset.changes = changes;
        }
        // Filling the dates also adds an empty "None" product.
        data.datasets = data.datasets.filter((dataset) => dataset.changes.size);
        return data;
    }
}

export class CostHistoryGraphRenderer extends GraphRenderer {
    getLineChartData() {
        const data = super.getLineChartData();
        if (isCostTimeline(this.model.metaData)) {
            for (const dataset of data.datasets) {
                dataset.stepped = true;
                if (data.labels.length > 3) {
                    // Only mark the dates of a change.
                    dataset.pointRadius = (context) =>
                        dataset.changes?.has(context.dataIndex) ? 4 : 0;
                }
            }
        }
        return data;
    }

    getScaleOptions() {
        const options = super.getScaleOptions();
        if (isCostTimeline(this.model.metaData) && options.y) {
            // Small changes are invisible on an axis that starts at zero.
            options.y.beginAtZero = false;
            delete options.y.suggestedMin;
            delete options.y.suggestedMax;
        }
        return options;
    }
}

registry.category("views").add("cost_history_graph", {
    ...graphView,
    Model: CostHistoryGraphModel,
    Renderer: CostHistoryGraphRenderer,
});
