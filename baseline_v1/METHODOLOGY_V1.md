# Methodology and architecture

## Problem
Inventory planners need a forecast of how many units could sell over their replenishment lead time. In this historical demonstration, observed positive-sale units approximate demand; availability information is absent.

## Cohort and data rules
The UCI original contains 541,909 transaction rows. The 477,422 qualifying UK positive product sale lines are filtered by numeric invoice (non-cancellation), positive unit price/quantity, product-like code and complete edge dates. Candidate SKUs are chosen from the earliest window **only**, ranked by quantity and deterministic SKU tie-break. It yields 11,707 cohort transaction lines and 4,464 daily SKU entries (372 dates × 12 codes). Days without qualifying sales are recorded as zero, which is a data observation rather than proof of zero demand. Source duplicate-looking lines retained because a legitimate repeat transaction is possible. Returns/cancellations excluded. Values reflect gross positive sales, not revenue net of returns or margin.

| Window | Boundary |
|---|---|
| Initial training | 2010-12-02 — 2011-09-01 |
| Rolling validation | 2011-09-02 — 2011-10-13 |
| Rolling holdout | 2011-10-14 — 2011-12-08 |
| Archive-end forecast | 2011-12-09 — 2011-12-15 |

Training includes lag 1/7/14/28, trailing mean 7/14/28, standard deviation 28, cyclic weekday/month, elapsed days and SKU (one-hot for global models). Target is raw positive recorded units; predictions clipped to nonnegative. HGB early stopping disabled to avoid hidden random validation splits. Model settings fixed: Ridge alpha 10; HGB 100 iterations, max 15 leaves, min 25 leaf samples, L2 5, seed 42. No hyperparameter tuning on holdout.

Each origin fits only past data and recursively inserts predictions during the seven-day horizon. Validation selects minimum pooled WAPE, then holdout scores all unchanged candidates for descriptive comparison. Subsequent origins can include earlier block outcomes now in the past. Holdout is not a single 56-day fixed-origin test. After scoring, operational candidate is refitted/updated on all observations for the archive-end seven-day forecast.

## Metrics
MAE = average absolute unit error. RMSE penalizes large errors. WAPE = sum |actual−prediction| / sum actual × 100. Zero denominator is undefined, not zero. Bias = sum(prediction−actual) / sum actual × 100. WAPE can exceed 100%; it is not a bounded accuracy score. Secondary seven-day total WAPE sums each SKU/origin same frozen daily predictions, then calculates errors across the week totals. This contextualizes inventory lead windows; it was not used for model choice.

## Inventory scenario
Inputs: on-hand, inbound, lead time, review period, service-level assumption. Forecasts span seven days; lead plus review cannot exceed seven. Inventory position = on-hand + inbound; no backorders. For horizon h, safety stock approximates z × SD(validation daily residual) × sqrt(h). Reorder point = ceiling(lead-time forecast + lead-time safety stock). Order-up-to target applies lead+review horizon; suggested units = max(0,target−position) only when position ≤ reorder point. Normal independent residual assumption is not empirically calibrated; no cost constraints, minimum order sizes, uncertain lead times or physical inventory data. Explicitly a planning learning exercise, not optimization/guaranteed service.

## SQLite schema
```
sku [PK sku] --1:N--> daily [PK day, sku; nonnegative units/revenue]
             --1:N--> forecast [PK day, sku; nonnegative prediction]
             --1:1--> residual [PK sku; validation residual SD]
metrics, weekly_metrics, sku_metrics, fold_metrics, backtest (derived evaluation tables)
metadata [PK key; run/provenance JSON]
```
Store is rebuilt atomically from pinned aggregate and artifact receipts. Read APIs are parameterized; connections use mode=ro and query_only. Local API has no remote authentication. Deployment should add TLS/authentication/monitoring and validate business-specific stock data.

## Reproducibility
Raw hash and aggregate hash recorded in provenance. Versioned package dependencies, random state, fixed cohort and chronological boundaries provide rerun evidence. Holdout metrics are recomputed independently in tests from persisted predictions; additional checks compare all outputs of a second forecast run.
