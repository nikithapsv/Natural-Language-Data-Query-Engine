# Testing

Run `pytest -q` from `backend`. Tests create workbooks in memory to check upload, multi-sheet selection, invalid files, API contracts, and actual Pandas results for aggregation, filtering, grouping, ranks, dates, percentages, and missing values.

Generate manual demo files with `python data/generate_samples.py`. The fixed-seed generator creates employees (1,003 rows including intentional duplicates) and sales (1,202 rows), with missing values, dates, categories, and realistic numerical variation.

