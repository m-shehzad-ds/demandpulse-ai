# DemandPulse AI 2.0 · Study, demo and interview guide

## In simple English

DemandPulse looks at old shop transaction data and tries to predict the next seven days of **recorded units sold**. First it finds why sales are difficult to predict. It compares normal averages, intermittent-sales models and machine-learning models. The new candidate was chosen using earlier data. It performed worse on the same old test dates, so the earlier V1 average stays the conservative incumbent. The app also shows wide uncertainty bands and allows you to compare hypothetical stock plans without making real orders.

## What you can demonstrate

1. Run Setup and Start following the README. Dashboard runs at localhost. API launcher opens /docs. Internet only needed to install deps.
2. Overview: explain the bad V1 WAPE and the new candidate's worse test WAPE. Explain lower WAPE is better and the same historical test was already seen, therefore no fresh test claim.
3. Demand diagnostics: show 1,476 no-sale observations, Saturday zeros, ADI/CV² and product 23166's concentration. Explain why zero sales cannot prove zero demand.
4. Product forecast: pick two codes. Compare incumbent V1, Croston rate and broad intervals. Export CSV and HTML.
5. Model comparison: switch development selection vs retrospective holdout. Show which method won selection (Croston-SBA, 92.88%) and how it worsened holdout (98.34% vs V1 95.43%). Weekday shrinkage scored lower (89.03%) only on already-seen historical holdout, so don't promote.
6. Uncertainty: 93.75% empirical coverage and mean width 416.33 units; nominal 90% marginal intervals from earlier calibration only. Explain broad interval can cover more but still be unhelpful.
7. Inventory scenarios: change stock, pack size, lead time and cost inputs. Explain V1 incumbent vs V2 experimental point/stress. Show HTML download. There is no actual order.
8. Data lineage: show time splits, source license and hash; original V1 preserved.

## Architecture and technology

- `ingest.py`: source checks, product selection and aggregation. The original V1 path remains unchanged.
- `forecast.py`: original V1 recursive baseline and historical evaluation. Its frozen receipts stay in artifacts/.
- `advanced.py`: pre-validation tuning, time-aware selection, direct features, Croston-SBA/TSB, separate calibration, retrospective comparison and diagnoses.
- `v2store.py`: SQL building separate V2 tables while maintaining V1 archive.
- `v2inventory.py`: hypothetical scenario math, no order actions.
- `reports.py`: generates local HTML from genuine SQL results.
- `api.py`: V1 and V2 validated read routes. FastAPI is a local backend.
- `dashboard/app.py`: Streamlit + Plotly frontend and exports.
- `scripts/reproduce_v2_check.py`: independent rerun in temporary storage.

Python/pandas/NumPy handle data; scikit-learn implements linear/tree/classification algorithms; SQLite gives a portable data store; Plotly and Streamlit make interactive views; FastAPI and Uvicorn serve local read-only endpoints; pytest tests logic and integration.

## Interview questions

**1. What is intermittent demand?** Many zero or no-recorded-sale dates between positive observations. It may reflect sparse purchasing or unavailable stock; sales alone cannot identify the cause.

**2. What is ADI?** Average demand interval: number of calendar days divided by number of positive-sale dates.

**3. What is CV²?** Squared ratio of standard deviation to mean of positive quantities; a descriptive variability indicator.

**4. How does Croston work?** Separately smooth event size and interarrival interval, then divide to estimate sale rate. SBA applies a bias adjustment, (1−alpha/2).

**5. How does TSB differ?** Smooth event probability every day including zeros, and positive sale size only on positive dates. Their product yields expected rate.

**6. Why consider weekday-conditioned averages?** Real recorded sales strongly differ by day. Saturday had zero recorded positive units in this archive. Future weekday known at prediction time.

**7. What is a direct forecast?** Fit target at origin+h using only observed origin-history features and known future calendar/horizon, rather than recursively treating past predictions as new observed events.

**8. Why two-part/hurdle model?** Predict probability that sales are positive and conditional expected quantity; multiply them to estimate daily units. Zero events and positive magnitude are different mechanisms.

**9. Why WAPE?** Sum absolute error divided by sum actual; handles individual zero rows, undefined if total actual is zero. It can exceed 100%, so do not call 95% an accuracy.

**10. What selected the V2 model?** Tuning uses four earlier origins, selection uses first four original validation origins. Croston-SBA alpha .15 minimized daily selection WAPE; the holdout does not select models.

**11. Which model wins the test?** Retrospectively weekday shrinkage scored 89.03%, but holdout is not a selection set and was already seen. Chosen Croston worsened to 98.34%. Preserve V1 incumbent 95.43%.

**12. Was the test untouched?** Not in the broader research sense because V1 holdout scores were known before this upgrade. We reused exact windows to compare and did not programmatically tune/select on them. Need fresh test for credible promotion.

**13. Why separate calibration from model selection?** The residual thresholds should come from later development data not used to select the candidate, and never from holdout.

**14. How are these intervals computed?** Normalize absolute residual by origin trailing mean floored at 1. Per horizon 24 normalized scores; take 23rd order statistic for nominal 90%, rescale for prediction, lower clipped to zero.

**15. Does 93.75% coverage guarantee 90% service?** No. Marginal retrospective prediction coverage is not a stock-fill guarantee, and time-series exchangeability is not assured.

**16. What is interval width?** Upper minus lower. Wider intervals may improve coverage but are less informative. Selected mean width 416.33 units.

**17. Why sum upper endpoints for stress tests?** Conservative hypothetical scenario; not a simultaneous or cumulative probability bound. It may greatly overstate stock needs.

**18. How are orders calculated?** At/below reorder point, gap to order-up-to target rounded up to case pack. Assumed unit cost times quantity is illustrative; no real order placement.

**19. Why keep V1?** Chosen V2 worsened on comparable test; process improvement is valuable but not enough to promote prediction. Neither method is ready for live deployment.

**20. How do you prevent SQL injection?** Fixed query structure, parameterized values, mode=ro/query_only; API refuses invalid SKU and bounds.

**21. How do you ensure reproducibility?** Same licensed input hash, fixed source/aggregate, explicit chronological boundaries, preserved V1 archive, pinned requirements, independently rerun outputs and automated tests.

**22. What evidence did you actually test?** Explain the documented Linux, API, browser and automated scope; do not claim native Windows, hosted CI or production deployment.

**23. What is genuine business impact?** No verified cost savings or inventory outcomes. The project demonstrates method evaluation, learning and transparent scenarios.

**24. Your contribution?** This is a portfolio project implemented with AI assistance and directed by the owner. Describe only actual review, learning and independent changes you perform.

## Practical exercises

- Trace one SKU's recorded zero rate and compute ADI manually from its daily data.
- Recompute WAPE from five sample actual/prediction pairs; include two zeros.
- Explain three chronological cutoff dates and draw why direct target date cannot exceed training cutoff.
- Hand-calculate one Croston smoother update and compare TSB probability after ten no-sale days.
- Recreate one interval threshold rank (24 residual scores, rank 23), and compare narrow/wide interval usefulness.
- Change case pack from 1 to 12, on-hand from 100 to 0, and manually verify rounded order quantity.
- Add a unit test for a positive inventory position above reorder point. Keep original files unchanged; use a new branch/private working copy.
- Design a fresh, later chronological test using newly authorized availability data before testing any candidate promotion. Do not reselect using archived holdout.

## Resume drafts (only after you can explain and demonstrate them)

- Developed an AI-assisted historical demand forecasting research workbench with chronological tuning, intermittent-sales methods, direct-horizon ML, calibrated uncertainty and matched V1 retrospective comparison.
- Implemented original Python/SQLite/Streamlit retail analytics and read-only FastAPI endpoints, scenario testing, CSV/HTML reports and reproducible validation.
- Evaluated model limitations and documented why the validation-selected candidate was not promoted when it underperformed the frozen incumbent on a previously evaluated holdout.

Avoid claiming professional employment, real revenue, current market performance, production accuracy, inventory savings or sole independent authorship.
