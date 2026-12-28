# TradeSight Export Analytics — Strategic Report

## 1. Methodology
- Cleaned and standardized multi-country export shipment data using Python (`pandas`, `numpy`).
- Computed budgeted vs. actual FX revenue in INR (`fx_impact_inr`) across 12 export markets.
- Ranked clients by net profit and margin %, and flagged SLA transit delays (>15 days) and missing KYC records.
- Built an 8-KPI Power BI executive dashboard and an automated weekly SMTP email reporter.

## 2. Key Findings & Recommendations
- **12-Country Scope**: Top markets (USA, Germany, UK, UAE, Singapore) drive the majority of net profit.
- **Currency Impact**: FX volatility directly affects margins; forward hedging is recommended for USD and EUR corridors.
- **Compliance & Logistics**: Enforcing pre-shipment KYC checks and optimizing transit SLAs reduces compliance flags and protects margins.
