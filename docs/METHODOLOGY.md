# DemandPulse AI 2.0 — Technical methodology

## Preserve and investigate

The original Version 1 release is frozen: the aggregate SHA-256, all 5,880 V1 backtest rows, original metrics, V1 future predictions and original private ZIP checksum remain preserved. V2 adds research methods without overwriting the original receipts. Same data source: Daqing Chen (2015), UCI Online Retail, DOI 10.24432/C5BW33, CC BY 4.0. The aggregate includes 372 days × 12 training-selected products; no raw customer rows are distributed.

The V1 daily held-out pooled WAPE of 95.425028% is poor. Full-window descriptive diagnostics (not selection inputs) found 1,476/4,464 zero recorded sales, every Saturday zero, six lumpy SKU codes by conventional ADI≥1.32 and CV²≥.49 threshold, and SKU 23166 top four days representing 97.19864% of its recorded units. All SKU diagnostics are descriptive; unavailable stock, closures and bulk purchases cannot be causally inferred.

## Experiment design and anti-leakage contract

- Original 12-product cohort selected only on initial training (ending 2011-09-01). Note that the extra tuning period lies within that already-fixed training cohort, so SKU selection is not a fully independent inner-fold operation; it does not inspect original validation or test outcomes. We do not change cohort.
- Four rolling earlier tuning origins 2011-08-04, 08-11, 08-18, 08-25; 17 predefined parameter combinations. Tune within each method by minimum pooled daily WAPE.
- First four V1 validation origins 2011-09-01, 09-08, 09-15, 09-22; compare tuned method configurations and V1 incumbent; choose minimum pooled WAPE.
- Final two 2011-09-29 and 10-06 reserved for uncertainty calibration; only chosen method is scored on calibration.
- Eight identical V1 test origins 2011-10-13 through 12-01; each next seven calendar days scored, 672 predictions per method. All archived V1 selected predictions/actuals matched exactly. Candidate selection is frozen in code before calibration and V2 holdout calculation.
- Previous V1 test score was known when designing V2; therefore this is **retrospective** and not evidence of a novel independent holdout. V2 grid selection inputs nevertheless contain no held-out outcomes. No post-holdout method promotion occurs. A new genuinely untouched temporal sample is needed for future model selection.
- The operational archive-end forecast uses all available historical data after testing; V1 remains the conservative incumbent because V2 selected Croston-SBA did worse on comparable holdout. Neither is production-ready.

## Methods

| Method | Technical design | Grid |
|---|---|---|
| V1 incumbent | Recursive trailing 28-day mean; exact archived replay | Frozen |
| Weekday mean | Direct average of same weekdays in past calendar observations | 4, 8, 12 weeks |
| Weekday shrinkage | Blend same-weekday mean with unconditional recent mean | 8 weeks; .60 or .85 weekday weight |
| Croston-SBA | Separate exponential smooth size and interarrival; rate (1-alpha/2)×size/interval | alpha .05, .15, .30 |
| TSB | Smooth binary event probability each day and positive size only on events, product of both | (.10,.05), (.10,.15), (.25,.15) |
| Direct ridge | Global L2 linear model on SKU, observed history, known calendar and explicit horizon | alpha 10, 100 |
| Direct HGB | Histogram gradient boosting on same design; no random early stopping | leaves 15/l2 5; leaves 31/l2 10 |
| Direct hurdle | Logistic probability of positive sale × nonnegative Ridge prediction of conditional positive quantity | alpha/C 10/.5 or 100/2 |

Direct models feature origin-observed lags (1, 7, 14, 28), trailing means 7/14/28/56, std/max/median, positive rates and size, days since positive, weekday-conditioned means and recent trend; future weekday/month and horizon are known at origin. Every training row predicts an observed origin+h target no later than supplied cutoff. Predict future horizon directly, never inject fractional predictions as observed event indicators. Global models use one-hot SKU and standardization where appropriate.

## Uncertainty

Scale = max(1, trailing 28-day observed mean) at each origin. Calibration score = |actual−prediction| / scale. For each horizon use two disjoint calibration origins × 12 SKUs = 24 scores. Nominal 90% interval radius = scale × score order statistic rank ceil((24+1)×.90)=23. Lower truncated at zero, upper untruncated. Pointwise marginal intervals; scale estimated only with origin history, no held-out calibration. Time-series dependence and cross-SKU heterogeneity mean exchangeability is not assured. Empirical reused-holdout coverage 630/672 = 93.75%, mean width 416.33 units. Coverage by horizon/SKU exported; interval width and retrospective reuse matter.

## Evaluation interpretation

V2 selected Croston-SBA alpha .15 on development WAPE 92.883528% vs V1 94.540147% in same selection slice. Exact same-window historical test: Croston 98.342466%, V1 95.425028%, difference +2.917438 percentage points (worse). Weekday shrinkage 89.030155% and hurdle 90.927232% look encouraging on reuse, not chosen, not approved for operational promotion. Selected MAE 107.64 vs V1 104.45. Secondary seven-day SKU/origin sum WAPE selected 62.50%, V1 60.18%. No WAPE-based accuracy claim.

## Database / API / scenario architecture

V2 SQLite builder uses original V1 read-only tables and adds v2_comparison_predictions, metrics, weekly_metrics, sku_metrics, tuning_metrics, calibration_predictions, calibration, intervals, coverage, explanations, future and diagnostics. Unique future/interval keys and query-only SQLite connections. V2 API type/range validation; no outbound operations. All V1 APIs remain read-only. Report exports are local static HTML tables or CSV built from frozen data.

Scenario: inventory position = user-assumed on-hand + inbound (no backorders). For point vector forecast, reorder point = ceil(sum(lead forecast)+manual buffer); target = ceil(sum(lead+review forecast)+manual buffer). At/below trigger, order gap rounds up to chosen case pack; optional assumed GBP unit cost multiplied by units. Compare incumbent V1 point, experimental V2 point, V2 summed marginal upper endpoints (stress envelope). Summing marginal endpoints does not constitute a jointly calibrated bound or verified service guarantee. No real purchase or inventory operation.

## Practical limitations

The archive is old positive-sale evidence. There is no current company dataset, true demand availability, measured supplier timing, actual purchase/holding costs, or calibrated service policy. No production deployment, native Windows verification or claims of business outcomes. Future work: genuinely fresh temporal test, product-specific cost function, more calibration origins, probabilistic intermittent models and actual availability data.
