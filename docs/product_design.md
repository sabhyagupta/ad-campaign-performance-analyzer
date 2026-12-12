# Product Design: Ad Campaign Performance Analyzer

## Purpose and user

Help a marketer compare which campaigns and channels deliver results, using campaign data loaded from a CSV.

## Core workflow

1. Start with the bundled assignment dataset or select the earlier alternate dataset.
2. Optionally upload a supported CSV.
3. Narrow the data with global date, channel, campaign goal, and customer segment filters; reset them together when needed.
4. Review the same filtered rows across Overview, Platform Performance, Campaign Deep-Dive, and Trends Over Time.

## Tab design

- **Overview:** spend, conversions, CTR, CPC, and average ROI cards; spend and conversions over time; Top 5 campaigns by ROI.
- **Platform Performance:** channel comparison charts and a summary table of spend, traffic, conversion, and ROI metrics.
- **Campaign Deep-Dive:** searchable and sortable campaign table plus impressions-to-clicks-to-conversions funnel.
- **Trends Over Time:** choose spend, clicks, conversions, or ROI and inspect daily or weekly results.

## Feedback and empty states

- Missing or invalid CSV structure produces a readable error.
- Invalid rows are skipped with a count; no usable rows stops analysis with an explanation.
- If filters return no campaigns, each tab shows a message explaining how to recover.
- Reset Filters restores every filter to the current dataset's full range and values.

## Visual direction

Use a light, restrained analytics layout with clear metric cards, consistent channel colors, labeled axes, readable tables, and visible units. ROI and rates use percent suffixes; currency uses dollar formatting for the assignment dataset.

## Data note

The optional earlier dataset has synthetic audience/goal values assigned from campaign names. They are example labels, not verified campaign settings. Customer segment is not present in that alternate source.
