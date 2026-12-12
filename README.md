# Ad Campaign Performance Analyzer

A Streamlit dashboard for marketers to compare campaign performance across Facebook, Instagram, Pinterest, and Twitter. The default data is the assignment's 16-column advertising dataset.

## Run locally

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

The dashboard opens with `social_media_advertising_sample.csv`. Use the sidebar to choose the earlier supplied dataset as an alternate or upload a CSV.

## Assignment dataset cleaning

- `Acquisition_Cost` has currency symbols and separators removed and becomes numeric `Spend`.
- `Duration` is parsed into `Duration_Days`.
- `Date` is parsed as a date.
- `Conversion_Rate` is normalized to a decimal ratio, including source values written like `12.00%`.
- `Conversions` is derived by rounding `Clicks × Conversion_Rate` to a whole number.
- Invalid rows are skipped with a visible count; the app reports a clear error if no usable rows remain.

## Dashboard

All sidebar filters (date, channel, campaign goal, and customer segment) apply to all four tabs: Overview, Platform Performance, Campaign Deep-Dive, and Trends Over Time. The app includes KPI cards, platform summaries, a searchable/sortable campaign table, a campaign funnel, time trends, and a Top 5 campaigns by ROI table.

The assignment ROI values are averaged and displayed with a percent suffix, as specified in the brief. The earlier supplied dataset is supported as an alternate; its ROI decimal ratios are converted to displayed percentages. Its audience labels are synthetic, and it has no customer segment field.

## Design documents

- [Full project documentation](Project_Documentation.docx) (editable Word document for Drive upload).
- [Captioned dashboard video demo](Campaign_Performance_Demo.webm) (silent, approximately 38 seconds).
- [Product design](docs/product_design.md)
- [Technical design](docs/technical_design.md)
