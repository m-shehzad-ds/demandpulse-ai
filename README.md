# DemandPulse AI 2.0 · Intelligent demand forecasting and inventory research

**Professional local research upgrade** to the verified DemandPulse AI 1.0, with original V1 baseline evidence preserved. This AI-assisted application explores intermittent sales, direct multi-horizon predictions, honest model selection, uncertainty and hypothetical replenishment planning.

> **The new selected model did not beat V1 on held-out data.** Version 1 trailing 28-day mean stays the conservative incumbent; Version 2 validation-selected Croston-SBA is an experimental candidate. The previously observed historical test window is reused only for a comparable retrospective analysis. No candidate is promoted based on its holdout score.

## Why V1 struggled

The genuine UCI Online Retail dataset has 541,909 raw transaction rows. Its 12 training-selected UK SKU cohort contains 4,464 daily observations with 1,476 zero-recorded-sale observations. Every Saturday in the archive has zero recorded sales. SKU 23166's four largest sale days account for 97.20% of total recorded units for that product. These descriptive patterns show bulk-sale concentration and calendar effects, not causal stockout proof.

## Research design

Seven new V2 method families use a predeclared small grid of 17 parameter configurations and four earlier rolling development origins for hyperparameter tuning. Candidate comparison uses the **first four** of the original six validation origins; the final two are reserved for calibration of the selected candidate. The exact eight V1 historical holdout origins are then compared, 672 SKU-day predictions per method, with all 672 original V1 baseline values matching exactly. The V1 holdout was seen before V2 development; this is an honest retrospective comparison, not fresh independent generalization evidence.

| Method | Development selection WAPE | Same-window retrospective test WAPE |
|---|---:|---:|
| Frozen V1 trailing mean | 94.54% | 95.43% |
| Croston-SBA **V2 selection** | **92.88%** | 98.34% |
| TSB | 100.58% | 96.74% |
| Weekday seasonal mean | 99.62% | 89.59% |
| Weekday shrinkage | 96.35% | 89.03% |
| Direct horizon Ridge | 96.89% | 94.01% |
| Direct horizon gradient boosting | 94.19% | 93.19% |
| Direct two-part hurdle | 99.33% | 90.93% |

Selected Croston-SBA (alpha=.15) was 2.92 percentage points worse than V1 on historical holdout; daily MAE 107.64 vs V1 104.45. Secondary seven-day total WAPE was 62.50% vs V1 60.18%. Weekday shrinkage had lowest retrospective daily error (89.03%) but was **not selected**; it is a subject for testing on genuinely new data. Nominal 90% normalized-residual intervals achieved **93.75% empirical marginal coverage (630/672)** with mean width **416.33 units**. Coverage with wide intervals is not a production assurance or a joint lead-time probability bound.

## Seven interactive workspaces

1. **Overview** — V1 and V2 metrics, explicit non-promotion and historical trend.
2. **Demand diagnostics** — zero rates, weekday behavior, ADI/CV², product concentration.
3. **Product forecast** — selected experimental point, frozen V1 point, nominal interval, explanations and CSV/HTML reports.
4. **Model comparison** — development selection vs reused holdout, error comparison, product replay, tuning evidence.
5. **Uncertainty** — empirical coverage by horizon and SKU, pointwise band replay.
6. **Inventory scenarios** — hypothetical V1 incumbent, V2 point and V2 summed upper stress envelope with case pack, manual safety buffer and assumed cost.
7. **Data lineage** — source hash, frozen V1 inputs and time boundaries.

## Architecture

```
UCI licensed source → ingest.py → sanitized daily aggregate (V1 frozen)
                                    ↓
V1 archived predictions → advanced.py → tune → select → calibrate → historical replay
                                    ↓
                             artifacts/v2/
                                    ↓
             v2store.py (SQLite V1 + V2 read-only analytics)
                ↙                                      ↘
  Streamlit 7-view dashboard                      FastAPI /v2/*
                ↓                                      ↓
      scenario planner & CSV/HTML evidence exports (no orders)
```

No external account access or API key required. Original source archive is excluded. The included CC BY 4.0 aggregate and derived artifacts enable local runtime after dependency installation.

## Setup and installation

Python 3.12 is required. On Windows, extract the folder, install [Python 3.12](https://www.python.org/downloads/), run **Setup_DemandPulse.bat**, then **Start_DemandPulse.bat** and open http://127.0.0.1:8501. To use a different port: `Start_DemandPulse.bat 8502`. Run **Start_API.bat** separately for http://127.0.0.1:8000/docs. Press Ctrl+C to stop. Internet needed only for dependency installation or downloading the original archive to reproduce from source.

Linux/macOS:
```bash
bash setup.sh
bash start.sh
# in another terminal:
PYTHONPATH=src .venv/bin/python -m uvicorn demandpulse.api:app --host 127.0.0.1 --port 8000
```
V1 read-only endpoints remain available; V2: GET /v2/health, /v2/forecast/{sku}, /v2/metrics?phase=holdout, /v2/uncertainty, /v2/diagnostics/{sku}, /v2/inventory/{sku}. Local demo only; no production authentication.

Optional `docker compose up --build` provides loopback dashboard/API ports. Docker and hosted CI configuration supplied, not claimed executed. CI workflow is manual-dispatch; no external runs start automatically. Native Windows execution is not independently verified.

## Reproduction

```bash
export PYTHONPATH=src OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
# Windows CMD: set PYTHONPATH=src
python -m demandpulse.v2store
pytest -q
python scripts/reproduce_v2_check.py
```
V2 reproduction runs into temporary storage and compares all released V2 numerical receipts. The baseline V1 artifacts under artifacts/ are unchanged; V2 outputs reside in artifacts/v2/. `baseline_v1/` includes original V1 release manifest and ZIP checksum, and historical V1 documentation. For a raw-source reconstruction, download the pinned licensed original via `python -m demandpulse.ingest` **on a separate local copy**; the source SHA-256 is pinned, and derived aggregate SHA-256 checked. Do not overwrite frozen V1 evaluation results.

## Screenshots

![Actual overview](evidence/v2_screenshots/01_overview_desktop.png)

![Actual forecast comparison](evidence/v2_screenshots/04_comparison_desktop.png)

![Actual uncertainty view](evidence/v2_screenshots/05_uncertainty_desktop.png)

## Read before using in a portfolio

[Dataset attribution](DATA_ATTRIBUTION.md) · [V2 technical methodology](docs/METHODOLOGY.md) · [V2 learning and interview guide](docs/LEARNING_GUIDE.md) · [Quality assurance](docs/QA.md).

No fabricated business metrics or physical inventory. Observed positive-sale quantities are not latent demand, no sale does not prove closure or stock-out, and the 2010–2011 data cannot forecast today's market. The hypothetical scenario calculator is not optimized with genuine costs/inventory and summed upper endpoints are not a cumulative probability guarantee. A new recent, genuinely untouched dataset and reliable availability/lead-time data are needed before any deployment or model promotion. AI assistance used; work through the learning material and independently explain/modify the project before claiming technical skills.
