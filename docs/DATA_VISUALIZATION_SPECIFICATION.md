# BasketIQ — Data Visualization Specification (`AnalyticsCharts.jsx`)

Zero third-party monolithic charting bundles were added (`npm audit` surface unchanged). All interactive visualizations in [AnalyticsCharts.jsx](../frontend/src/components/analytics/AnalyticsCharts.jsx) are deterministic SVG + semantic table components:

| Component | Visualization Type | Mathematical / Truthful Binding |
|---|---|---|
| `GroupedBarChart` | Vertical multi-series bar plot | Explicit 0-origin tick scaling, hover inspection tooltips, exact formatted labels. |
| `LineTrendChart` | Multi-series chronological / sensitivity curve | Interpolates points strictly at observed `min_support` / `k` / monthly steps. |
| `ErrorBarCIPlot` | Horizontal point + 95% CI whisker plot | Plots `mean` + `[ci_low, ci_high]` directly from B=2,000 customer-cluster bootstrap replicates. |
| `ScatterPlot` | Real 2D coordinate scatter | Projects sampled customer (`frequency`, `monetary`) or Pareto (`HR@5`, `Margin %`) points coloured cleanly by cluster/dominance without fabricated jitter. |
| `HeatmapGrid` | Intensity table matrix (7×24 IST) | Renders exact `Mon–Sun × 00–23` training order density with keyboard/hover exact cell counts. |
| `RadarPolygon` + `ContributionWaterfall` | 6-signal BVS geometry | Displays raw normalized `[0,1]` signal intensity on 6 axes + exact weighted addition `raw * w = +contrib`. |
