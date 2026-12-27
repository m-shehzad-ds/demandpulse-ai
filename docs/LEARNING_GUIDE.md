# DemandPulse AI · Learning, demo and interview guide

## Explain the project in easy English
DemandPulse is a local retail sales forecasting dashboard. It takes genuine historical shop transaction data, adds up recorded units for each of 12 products for every day, compares forecasting methods using future-like tests, and helps you understand a safe stock planning calculation. It does not know actual current stock or forecast 2026 sales.

### 60-second interview explanation
“I studied an open retail transaction dataset from UCI and created a reproducible workflow that removes irrelevant lines, aggregates daily product sales, and compares five forecast candidates. To avoid leakage I select products from the first training period, use chronological rolling origins, and freeze the choice on validation before holdout. The trailing 28-day mean beat the tested machine-learning models, although errors were still high. The SQLite store powers a Streamlit dashboard and local FastAPI. The inventory planner lets users set assumptions rather than claiming real stock or guaranteed service. This was developed with AI assistance, and I am working through the code to explain and modify it independently.”

## Windows install and run

See the README. After extracting the whole ZIP, run Setup, then Start, and open localhost. Stop with Ctrl+C. No API credentials are required. The app works locally after dependencies are installed. Use the separately supplied API launcher to see Swagger docs. Native Windows execution is not independently verified in this release.

## Guided live demonstration (5–7 minutes)

1. **Overview:** 12 product codes, 4,464 daily observations, recorded sales and historical gross value; explain weekly trend and no-sale gaps. Do not describe this as today's company revenue.
2. **SKU forecast:** choose two SKU codes; change history range; observe the dashed seven-day archive-end prediction. Download CSV. Explain that forecast values are expected units, not guaranteed counts.
3. **Model evaluation:** switch Validation/Held-out; choose a replay SKU/model. Interpret WAPE and MAE. Selected trailing mean daily holdout WAPE 95.43% is poor; seasonal naive WAPE 106.90%. Explain recurring fold updates and why complex ML isn't automatically better. Compare secondary seven-day total WAPE 60.18% only descriptively.
4. **Inventory planner:** set on-hand 100, inbound 0, lead 3, review 3, service assumption 95%. Lower on-hand to zero, compare suggested orders. These are hypothetical values and residual assumptions; no real reorder is sent.
5. **Data lineage:** inspect data citation, exact dates and receipt checksums. Explain why customer identities and original raw data were omitted.
6. **API:** open /docs. Try GET /health, GET /skus, GET /forecast/{sku}, GET /metrics and inventory request. Try an unknown SKU (404) and invalid lead/review days (422).
7. **Code:** show forecast.py features, model selection and block recursion; store.py parameterized SQLite queries; inventory.py formula; tests.

## Technologies

| Tool | Why used |
|---|---|
| Python | Data workflow, computation, API and dashboard |
| pandas/NumPy | Data filtering, date grids, aggregation, numeric loss |
| scikit-learn | Ridge and histogram gradient boosting comparison |
| SQLite | Portable relational analytics storage |
| Streamlit/Plotly | Interactive views and charts |
| FastAPI/Uvicorn | Validated local REST endpoints |
| pytest & Streamlit AppTest | Formula, schema, model boundaries, API and UI regression tests |
| Docker, GitHub Actions | Optional reproducible local containers and CI configuration |

## Source map
- `config.py`: paths, horizon, frozen source hash.
- `ingest.py`: attribution, secure ZIP handling, expected hash, cutoff-aware SKU cohort.
- `forecast.py`: feature generation, candidate fit, recursive prediction, validation/test metrics.
- `store.py`: SQLite schema, atomic DB rebuild, read-only SQL.
- `inventory.py`: reorder and safety stock scenario; no write actions.
- `api.py`: validated endpoints and HTTP errors.
- `dashboard/app.py`: dashboard routes, charting, filters and downloads.
- `scripts/reproduce_check.py`: recompute forecasts in temporary directory and compare saved values.
- `tests/`: actual automated test assertions.
- `artifacts/`: historical saved outputs, not current data.

## Technical interview questions and short answers

1. **What is a time series?** Ordered observations across time. The order matters because later data must not enter earlier predictions.
2. **Why not use a random train/test split?** It can train on future dates and make scores unrealistically good.
3. **What is data leakage?** Information unavailable at prediction time enters training or model selection. Here SKU ranking, every lag and each origin use only earlier data.
4. **What is lag 7?** Units recorded seven days before the target date; it approximates weekly seasonality.
5. **How is a recursive multi-step forecast generated?** Predict day one, append that prediction to history, then predict day two using those values. Do not inject unseen actuals.
6. **Why baseline first?** A simple comparison reveals whether complex models add value. In this actual validation, trailing mean won.
7. **What does Ridge do?** Linear regression with an L2 penalty to reduce large coefficient estimates.
8. **What is gradient boosting?** It combines successive tree learners to reduce residual errors. It did not beat the trailing-mean baseline here.
9. **Why use WAPE rather than ordinary MAPE?** WAPE weights error by total volume and avoids dividing each zero-demand row by zero. If total actual is zero, WAPE is undefined.
10. **Is 95.43% WAPE an accuracy score?** No. It is absolute error relative to total actual sales and can exceed 100%. The forecast is weak.
11. **Why is weekly-total error lower?** Daily over- and under-predictions can offset when aggregated within a SKU/origin block. This is a different descriptive target; not an alternative selection.
12. **What is MAE?** Mean absolute difference between predicted and actual units.
13. **What is a stockout and can this data identify one?** A product unavailable despite demand. No availability data here, so zero sales do not prove zero demand.
14. **What does inventory position mean?** On-hand plus inbound in this simplified scenario, excluding backorders.
15. **How is safety stock calculated?** Normal quantile × historical validation residual standard deviation × square root of lead days; approximate independent error assumption.
16. **What prevents excess orders?** There's no actual ordering. Calculator suggests quantities under input assumptions; operational constraints must be added independently.
17. **Why SQLite instead of PostgreSQL?** Simple local deployment without server management; suitable for small read-only analytics. Concurrent high-load production requires different design.
18. **What is a primary key?** A unique row identifier. Daily data use composite day+SKU keys.
19. **How do you prevent SQL injection?** Parameterized queries with placeholders; read-only connections.
20. **What does FastAPI validate?** Request types and bounds; missing SKU returns 404, invalid time horizon returns 422.
21. **What does reproducibility mean?** Same source hash, aggregate, dependency versions and procedure reproduce archived metrics within documented tolerance.
22. **Can this app forecast today?** Not from the 2010–2011 archive. Current reliable data and validation are needed.
23. **Was this production deployed?** No; local verified application and optional container/CI files only.
24. **Where did data come from?** UCI Online Retail, Daqing Chen (2015), DOI 10.24432/C5BW33, CC BY 4.0.
25. **Who built it?** AI-assisted implementation with the owner directing a learning project. Be honest about what you reviewed and independently modified.

## Modification tasks (do these yourself before claiming proficiency)
- Choose a different SKU and trace its raw aggregate in SQLite with a parameterized query.
- Change a scenario lead time and calculate the reorder point by hand.
- Add seasonal mean as a new exploratory model in a **new** version; select using validation and preserve an untouched later test period or disclose you've seen historical holdout. Do not overwrite frozen results.
- Add one unit test for backorders in a separate version and describe the new assumption.
- Explain why a naive model can beat a sophisticated model and propose a current-data validation plan.

## Suggested resume bullets — only after you can explain and demonstrate them

- Built and evaluated an AI-assisted historical time-series forecasting workflow on a fixed 12-SKU licensed retail cohort, applying rolling-origin validation, baseline comparisons and leakage safeguards.
- Designed a local Python/SQLite analytics application with Streamlit visualization, FastAPI endpoints, reproducibility tests and transparent inventory scenarios.
- Analyzed model limitations and observed that a simple trailing-mean baseline beat the tested complex candidates under the frozen validation and holdout protocol.

Avoid claiming real enterprise sales, actual inventory savings, improved business revenue, production uptime, or independent sole authorship.
