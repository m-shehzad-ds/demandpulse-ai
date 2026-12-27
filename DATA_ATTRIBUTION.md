# Data attribution and reuse

**Chen, D. (2015). Online Retail [Dataset]. UCI Machine Learning Repository. DOI: [10.24432/C5BW33](https://doi.org/10.24432/C5BW33).** Dataset page: https://archive.ics.uci.edu/dataset/352/online+retail

The source is explicitly licensed [Creative Commons Attribution 4.0 International](https://creativecommons.org/licenses/by/4.0/) (CC BY 4.0). It contains anonymized transaction data for an online retailer in 2010–2011. The original raw workbook/ZIP is NOT included. Users can separately download the licensed original through the provided script.

The **derived aggregate** data in `data/sku_daily.csv`, derived evaluation/forecast data in `artifacts/*.csv`, related provenance and aggregate charts are adapted from that CC BY 4.0 dataset, with attribution and the same license notice. Transformations: UK-only, positive-priced positive-quantity lines; exclude cancellations and non-product stock codes; exclude partial first/last dates; choose 12 SKU codes only by the pre-validation unit totals; daily aggregation, gross positive-sales value, zero-fill absent positive-sale dates. No customer IDs, invoice numbers, personal data, descriptions or exact transactions are redistributed. Model predictions are generated results, not observations.

The source's SHA-256 is pinned in `src/demandpulse/config.py`, and the actual aggregate SHA-256 is in `artifacts/provenance.json`. If the archive hash changes, the reproduction script will stop rather than silently substitute data.

The repository itself is private. The above license applies to attributed data and derived dataset portions; no separate open-source software license is granted simply by placing original application code in a private repository. All source-code rights remain with the applicable rights holders.

Version 2.0 uses the identical frozen V1 daily aggregate. Its additional derived outputs in `artifacts/v2/` and charts remain attributed to the CC BY 4.0 licensed dataset; no original UCI raw file is included in either release.
