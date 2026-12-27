# DemandPulse AI 2.0 — Verified release

Version 1.0 frozen and original private source/ZIP unchanged. Version 2 isolated workspace, no cloud publication or repository change during build.

## Actual quality assurance

| Check | Actual result |
|---|---|
| Clean Linux dependency installation | Fresh Python 3.12.16 V2 venv; pinned direct and notebook dependencies; pip check passed. |
| Unit/integration tests | **43/43 passed**; one third-party Starlette test-client deprecation warning. V1 archive integrity tests retained, V2 methods, chronology, comparison/calibration, no retrospective promotion, scenario validation, reports, SQL/API and seven dashboard route tests added. |
| Frozen V1 evidence | exact original aggregate and archived 5,880 predictions unchanged; 672 original baseline holdout values exact in V2 retrospective comparison. |
| Independent V2 experiment rerun | All 14 CSV sets and run metadata matched within declared 1e-7 tolerance, including 8,064 comparison predictions, 672 interval rows, 84 archive-end forecasts, 168 calibration predictions and 17 tuning combinations. |
| Local API / server | Actual localhost Streamlit health `ok` and Uvicorn /v2/health version 2.0 returned status ok. All six V2 endpoint families including invalid parameters/unknown SKU exercised with TestClient. |
| Chromium 158 local QA | **17 checks passed**: each seven desktop and seven mobile pages rendered (1440×1000 and 390×844), root-width check, no page-error events; genuine HTML overview export, product CSV seven rows + HTML, zero-stock control readback + three-row scenario CSV and HTML report. |
| Genuine screenshots | 14 captures: seven desktop and seven mobile. V2 screenshots separate from original V1 evidence. |
| V2 notebook | **7 code cells** executed in fresh-process IPython, actual outputs and zero errors. Native separate-kernel TCP/IPC socket restriction established in V1 environment; hosted notebook execution/Colab not claimed. Original V1 notebook preserved. |
| Privacy and data | UCI CC BY 4.0 attributed, no raw transactions, customer/invoice identifiers, private data, credentials, secret files, model binaries or real inventory. Same aggregate hash pinned. |
| Release validation | Allowlisted stage with file size/SHA-256/Git blob hash manifest, ZIP CRC/unique entries, raw-data exclusion. Clean extracted release tested separately with no raw archive. |

## Actual result (not claimed as improvement)

Selected Croston-SBA alpha 0.15: selection WAPE 92.883528%; same-window **retrospective** test WAPE 98.342466% vs V1 95.425028%. V1 remains conservative incumbent; Weekday shrinkage's 89.030155% test WAPE is descriptive, not promotion. 630/672 empirical marginal coverage 93.75%; width 416.33 units; nominal 90% not a service guarantee. All data are historical, not current demand or stock. No business outcome fabricated.

## Remaining limits
Native Windows and hosted Colab not independently tested; scripts supplied. Docker and manually-triggered hosted GitHub CI configuration included but no Docker runtime or external CI executed. Local demonstration only: no authentication, production deployment, external API charges, actual inventory transactions or real ordering. Reused holdout was examined before V2 development and cannot establish new model generalization. Fresh temporal data needed for promotion.

Source and test receipts are in artifacts/, artifacts/v2/ and evidence/v2_qa_receipt.json. Run the setup, v2store, pytest and reproduce scripts per README. Reproducible browser QA is in scripts/browser_v2_qa.py.
