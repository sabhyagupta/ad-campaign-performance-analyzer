# Technical Design: Ad Campaign Performance Analyzer

## Architecture

- Streamlit application in `app.py`.
- pandas handles CSV parsing, cleaning, filtering, and metric calculations.
- Plotly renders interactive charts and the campaign funnel.
- CSV loading is cached by file content; no campaign data is persisted to a database.

## Supported input formats

### Assignment dataset

The bundled `social_media_advertising_sample.csv` includes Campaign_ID, Target_Audience, Campaign_Goal, Duration, Channel_Used, Conversion_Rate, Acquisition_Cost, ROI, Location, Language, Clicks, Impressions, Engagement_Score, Customer_Segment, Date, and Company.

`Acquisition_Cost` is cleaned to numeric `Spend`; `Duration` becomes integer `Duration_Days`; percent strings such as `12.00%` become decimal conversion rates; and conversions are derived from clicks multiplied by conversion rate, rounded to a whole number. CTR is total clicks divided by total impressions. CPC is total spend divided by total clicks. Average CVR and ROI are arithmetic means of their source row values.

### Earlier alternate dataset

`Adcampainge_dashboard.csv` remains available from the sidebar. Its precomputed conversions are retained, its decimal ROI ratios are converted to percentage points for display, and its audience and goal fields are mapped to the dashboard. Customer segment is marked `Not provided` because the source lacks that field.

## Global filter flow

The sidebar returns date, channel, campaign goal, and customer segment selections. `apply_filters` creates one shared filtered DataFrame, and that same object is passed to all four tab renderers. Filter defaults derive from the active dataset. Reset Filters restores those current defaults.

## Metric calculations

- Total spend, clicks, impressions, and conversions: sums across filtered rows.
- CTR: total clicks / total impressions × 100.
- CPC: total spend / total clicks.
- CVR: average row conversion rate × 100.
- CPA: total spend / total conversions.
- Average ROI: arithmetic mean of filtered ROI values.
- Trends aggregate spend, clicks, and conversions by sum and ROI by mean; date spans over 90 days are grouped weekly.

Zero denominators return an unavailable value instead of raising an exception. No-match filters are handled in each renderer.

## Project files

- `app.py`: app and reusable load, clean, metric, filter, and rendering functions.
- `social_media_advertising_sample.csv`: default assignment dataset.
- `Adcampainge_dashboard.csv`: optional earlier dataset.
- `requirements.txt` and `pyproject.toml`: dependencies and Python version.
- `.streamlit/config.toml`: headless mode and light theme.
