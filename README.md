# TradeSight Export Analytics

## Overview
End-to-end export analytics pipeline and Power BI reporting solution covering 12 target countries, FX currency impact computation, client profitability ranking, trade compliance flags, 8 executive KPIs, and automated weekly email reporting.

## Files Included
- `tradesight_export_analytics.py`: Complete ETL and analytical pipeline using relative paths.
- `weekly_email_report.py`: Automated weekly HTML email report generator using SMTP.
- `Strategic_Report.md`: Executive summary, methodology, findings, and recommendations.
- `TradeSight_Dashboard.pbix`: Power BI interactive dashboard with 8 KPIs and country drill-downs.

## How to Run
1. `pip install pandas numpy`
2. `python tradesight_export_analytics.py`
3. `python weekly_email_report.py`
