import os
import pandas as pd
import numpy as np
from datetime import datetime, timedelta

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
OUTPUT_DIR = os.path.join(BASE_DIR, "output")
os.makedirs(OUTPUT_DIR, exist_ok=True)

TARGET_COUNTRIES = [
    "USA", "Germany", "UK", "UAE", "Japan", "Singapore",
    "Australia", "Canada", "France", "Netherlands", "South Korea", "Saudi Arabia"
]

FX_RATES = {
    "USA": ("USD", 82.5, 84.0), "Germany": ("EUR", 89.5, 91.0),
    "UK": ("GBP", 105.0, 108.0), "UAE": ("AED", 22.4, 22.8),
    "Japan": ("JPY", 0.56, 0.58), "Singapore": ("SGD", 61.0, 62.2),
    "Australia": ("AUD", 54.0, 55.5), "Canada": ("CAD", 60.5, 61.4),
    "France": ("EUR", 89.5, 91.0), "Netherlands": ("EUR", 89.5, 91.0),
    "South Korea": ("KRW", 0.061, 0.063), "Saudi Arabia": ("SAR", 21.9, 22.3)
}

def load_data():
    for fname in ["p134_shipments.csv", "da_b2b_orders.csv", "tradesight_raw.csv"]:
        fpath = os.path.join(BASE_DIR, fname)
        if os.path.exists(fpath):
            df = pd.read_csv(fpath)
            df.columns = df.columns.str.strip().str.lower()
            return df

    np.random.seed(42)
    rows = []
    clients = [f"Client_{i:02d}" for i in range(1, 26)]
    categories = ["Pharmaceuticals", "Textiles", "Auto Components", "IT Hardware", "Chemicals", "Agro Products"]
    for i in range(1, 1201):
        c = np.random.choice(TARGET_COUNTRIES)
        curr, b_fx, a_fx = FX_RATES[c]
        a_fx = round(a_fx * np.random.uniform(0.98, 1.02), 4)
        units = np.random.randint(50, 1200)
        price_fc = round(np.random.uniform(30, 400), 2)
        gross_fc = round(units * price_fc, 2)
        cost_inr = round(gross_fc * b_fx * np.random.uniform(0.60, 0.78), 2)
        days = np.random.randint(3, 25)
        kyc = np.random.choice(["Yes", "No"], p=[0.93, 0.07])
        rows.append({
            "order_id": f"TS-{10000+i}",
            "order_date": (datetime(2025, 1, 1) + timedelta(days=np.random.randint(0, 365))).strftime("%Y-%m-%d"),
            "customer_name": np.random.choice(clients),
            "country": c,
            "category": np.random.choice(categories),
            "quantity_units": units,
            "currency": curr,
            "gross_amount_fc": gross_fc,
            "budget_fx_rate": b_fx,
            "actual_fx_rate": a_fx,
            "total_cost_inr": cost_inr,
            "delivery_days": days,
            "kyc_verified": kyc
        })
    return pd.DataFrame(rows)

def run_pipeline():
    df = load_data()

    # 1. Currency Impact Calculation
    if "gross_amount_fc" in df.columns and "actual_fx_rate" in df.columns:
        df["budgeted_value_inr"] = (df["gross_amount_fc"] * df["budget_fx_rate"]).round(2)
        df["total_value_inr"] = (df["gross_amount_fc"] * df["actual_fx_rate"]).round(2)
        df["fx_impact_inr"] = (df["total_value_inr"] - df["budgeted_value_inr"]).round(2)
    else:
        val_col = "total_value_inr" if "total_value_inr" in df.columns else df.select_dtypes(include=np.number).columns[0]
        df["total_value_inr"] = df[val_col]
        df["fx_impact_inr"] = 0.0

    # 2. Net Profit & Margin
    if "total_cost_inr" in df.columns:
        df["net_profit_inr"] = (df["total_value_inr"] - df["total_cost_inr"]).round(2)
    else:
        df["net_profit_inr"] = (df["total_value_inr"] * 0.18).round(2)
    df["profit_margin_pct"] = np.where(df["total_value_inr"] > 0, ((df["net_profit_inr"] / df["total_value_inr"]) * 100).round(2), 0.0)

    # 3. Compliance Flags
    days_cond = (df["delivery_days"] > 15) if "delivery_days" in df.columns else False
    kyc_cond = (df["kyc_verified"] == "No") if "kyc_verified" in df.columns else False
    df["compliance_flag"] = np.where(days_cond | kyc_cond, "Flagged", "Compliant")

    # 4. 12-Country Analysis
    country_col = "country" if "country" in df.columns else df.columns[0]
    country_summary = df.groupby(country_col, as_index=False).agg(
        total_orders=("net_profit_inr", "count"),
        total_revenue_inr=("total_value_inr", "sum"),
        fx_impact_inr=("fx_impact_inr", "sum"),
        net_profit_inr=("net_profit_inr", "sum"),
        avg_margin_pct=("profit_margin_pct", "mean"),
        flagged_orders=("compliance_flag", lambda x: (x == "Flagged").sum())
    ).sort_values(by="net_profit_inr", ascending=False)

    # 5. Client Profitability Ranking
    client_col = "customer_name" if "customer_name" in df.columns else ("buyer_id" if "buyer_id" in df.columns else country_col)
    client_ranking = df.groupby(client_col, as_index=False).agg(
        total_orders=("net_profit_inr", "count"),
        total_revenue_inr=("total_value_inr", "sum"),
        net_profit_inr=("net_profit_inr", "sum"),
        avg_margin_pct=("profit_margin_pct", "mean")
    ).sort_values(by="net_profit_inr", ascending=False)
    client_ranking["profit_rank"] = client_ranking["net_profit_inr"].rank(ascending=False, method="dense").astype(int)

    # 6. 8 Executive KPIs
    kpis = pd.DataFrame([
        {"KPI": "1. Total Export Revenue (INR)", "Value": round(df["total_value_inr"].sum(), 2)},
        {"KPI": "2. Total Net Profit (INR)", "Value": round(df["net_profit_inr"].sum(), 2)},
        {"KPI": "3. Overall Profit Margin (%)", "Value": round((df["net_profit_inr"].sum() / df["total_value_inr"].sum()) * 100, 2)},
        {"KPI": "4. FX Currency Impact (INR)", "Value": round(df["fx_impact_inr"].sum(), 2)},
        {"KPI": "5. Total Shipments", "Value": int(len(df))},
        {"KPI": "6. Active Export Countries", "Value": int(df[country_col].nunique())},
        {"KPI": "7. Unique Clients", "Value": int(df[client_col].nunique())},
        {"KPI": "8. Compliance Pass Rate (%)", "Value": round((df["compliance_flag"] == "Compliant").mean() * 100, 2)}
    ])

    df.to_csv(os.path.join(OUTPUT_DIR, "fact_shipments.csv"), index=False)
    country_summary.to_csv(os.path.join(OUTPUT_DIR, "country_12_analysis.csv"), index=False)
    client_ranking.to_csv(os.path.join(OUTPUT_DIR, "client_profitability_ranking.csv"), index=False)
    kpis.to_csv(os.path.join(OUTPUT_DIR, "executive_8_kpis.csv"), index=False)
    print("Pipeline executed successfully! 8 KPIs generated.")

if __name__ == "__main__":
    run_pipeline()
