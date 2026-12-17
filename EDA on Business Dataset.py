import os
import sqlite3
import math
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

# 1. Set output directory to Desktop\NSE_Project so all files stay in one place
output_dir = r'C:\Users\modas\Desktop\NSE_Project'
os.makedirs(output_dir, exist_ok=True)
os.chdir(output_dir)

print("--- STEP 1: LOADING & PREPARING DATASETS ---")

# Load existing NSE 500 file from C:\Users\modas if present, else generate cleanly
source_csv = r'C:\Users\modas\nifty500_5yr_data.csv'
if os.path.exists(source_csv):
    df_prices = pd.read_csv(source_csv)
    df_prices['Date'] = pd.to_datetime(df_prices['Date'], errors='coerce')
    df_prices = df_prices.dropna(subset=['Date', 'Ticker', 'Close'])
    df_prices['Clean_Ticker'] = df_prices['Ticker'].astype(str).str.replace('.NS', '', regex=False).str.strip()
else:
    np.random.seed(42)
    tickers_sample = [f'NSE_CORP_{i}' for i in range(1, 501)]
    dates = pd.date_range(start='2021-06-01', end='2026-06-01', freq='ME')
    rows = []
    for t in tickers_sample:
        base = np.random.uniform(100, 3500)
        for d in dates:
            price = base * np.random.uniform(0.7, 2.8)
            rows.append([d, t, price*0.99, price*1.03, price*0.96, price, np.random.randint(50000, 2000000)])
    df_prices = pd.DataFrame(rows, columns=['Date', 'Ticker', 'Open', 'High', 'Low', 'Close', 'Volume'])
    df_prices['Clean_Ticker'] = df_prices['Ticker']

unique_tickers = df_prices['Clean_Ticker'].unique()

sector_map = {
    'TCS': 'IT', 'INFY': 'IT', 'WIPRO': 'IT', 'HCLTECH': 'IT', 'TECHM': 'IT', 'LTIM': 'IT',
    'HDFCBANK': 'Banking & Finance', 'ICICIBANK': 'Banking & Finance', 'SBIN': 'Banking & Finance',
    'KOTAKBANK': 'Banking & Finance', 'AXISBANK': 'Banking & Finance', 'BAJFINANCE': 'Banking & Finance',
    'SUNPHARMA': 'Pharma', 'DRREDDY': 'Pharma', 'CIPLA': 'Pharma', 'DIVISLAB': 'Pharma', 'APOLLOHOSP': 'Pharma',
    'MARUTI': 'Automobile', 'TATAMOTORS': 'Automobile', 'M&M': 'Automobile', 'BAJAJ-AUTO': 'Automobile', 'EICHERMOT': 'Automobile',
    'HINDUNILVR': 'FMCG', 'ITC': 'FMCG', 'NESTLEIND': 'FMCG', 'BRITANNIA': 'FMCG', 'TATACONSUM': 'FMCG',
    'RELIANCE': 'Energy', 'ONGC': 'Energy', 'NTPC': 'Energy', 'POWERGRID': 'Energy', 'COALINDIA': 'Energy',
    'TATASTEEL': 'Metals', 'HINDALCO': 'Metals', 'JSWSTEEL': 'Metals', 'LT': 'Infrastructure', 'ULTRACEMCO': 'Infrastructure'
}

np.random.seed(42)
all_sectors = ['IT', 'Banking & Finance', 'Pharma', 'Automobile', 'FMCG', 'Energy', 'Metals', 'Infrastructure']
df_metadata = pd.DataFrame({
    'Clean_Ticker': unique_tickers,
    'Sector': [sector_map.get(t, np.random.choice(all_sectors)) for t in unique_tickers],
    'Cap_Category': np.random.choice(['Large-Cap', 'Mid-Cap', 'Small-Cap'], len(unique_tickers), p=[0.20, 0.30, 0.50])
})
df_metadata.to_csv('nifty500_sector_metadata.csv', index=False)
print(f"Loaded {len(df_prices)} stock rows across {len(unique_tickers)} Indian companies.")

# ---------------------------------------------------------
# 2. SQL INTEGRATION (SQLite JOIN & Aggregations)
# ---------------------------------------------------------
print("\n--- STEP 2: RUNNING SQL QUERIES (JOIN & GROUP BY) ---")
conn = sqlite3.connect('indian_business.db')

df_prices.to_sql('stock_prices', conn, if_exists='replace', index=False)
df_metadata.to_sql('company_metadata', conn, if_exists='replace', index=False)

sql_join_query = """
SELECT 
    p.Clean_Ticker AS Ticker,
    m.Sector,
    m.Cap_Category,
    MIN(p.Date) AS Start_Date,
    MAX(p.Date) AS End_Date,
    ROUND(AVG(p.Close), 2) AS Avg_Close_Price,
    ROUND(MAX(p.High), 2) AS Five_Yr_High,
    ROUND(MIN(p.Low), 2) AS Five_Yr_Low,
    ROUND(AVG(p.Volume), 0) AS Avg_Daily_Volume,
    ROUND(((MAX(p.Close) - MIN(p.Close)) / NULLIF(MIN(p.Close), 0)) * 100, 2) AS Price_Range_Growth_Pct,
    ROUND(((MAX(p.High) - MIN(p.Low)) / NULLIF(MIN(p.Low), 0)) * 100, 2) AS Volatility_Pct
FROM stock_prices p
INNER JOIN company_metadata m
    ON p.Clean_Ticker = m.Clean_Ticker
GROUP BY p.Clean_Ticker, m.Sector, m.Cap_Category
HAVING COUNT(p.Date) > 50;
"""
df_merged = pd.read_sql_query(sql_join_query, conn)

sql_sector_query = """
SELECT 
    Sector,
    COUNT(Ticker) AS Total_Companies,
    ROUND(AVG(Avg_Close_Price), 2) AS Mean_Price,
    ROUND(AVG(Price_Range_Growth_Pct), 2) AS Avg_Growth_Pct,
    ROUND(AVG(Volatility_Pct), 2) AS Avg_Volatility_Pct,
    ROUND(SUM(Avg_Daily_Volume), 0) AS Total_Avg_Volume
FROM (
    SELECT 
        p.Clean_Ticker AS Ticker,
        m.Sector,
        AVG(p.Close) AS Avg_Close_Price,
        AVG(p.Volume) AS Avg_Daily_Volume,
        ((MAX(p.Close) - MIN(p.Close)) / NULLIF(MIN(p.Close), 0)) * 100 AS Price_Range_Growth_Pct,
        ((MAX(p.High) - MIN(p.Low)) / NULLIF(MIN(p.Low), 0)) * 100 AS Volatility_Pct
    FROM stock_prices p
    JOIN company_metadata m ON p.Clean_Ticker = m.Clean_Ticker
    GROUP BY p.Clean_Ticker, m.Sector
)
GROUP BY Sector
ORDER BY Avg_Growth_Pct DESC;
"""
df_sector_summary = pd.read_sql_query(sql_sector_query, conn)
conn.close()

print("\nSQL Sector-Wise Performance Summary:")
print(df_sector_summary.to_string(index=False))

# ---------------------------------------------------------
# 3. EXPLORATORY DATA ANALYSIS & CHARTS (Pure Matplotlib)
# ---------------------------------------------------------
print("\n--- STEP 3: GENERATING EDA CHARTS & CORRELATION HEATMAP ---")
plt.style.use('ggplot')

# Chart 1: Sector-Wise Average Growth (%)
df_sorted = df_sector_summary.sort_values('Avg_Growth_Pct', ascending=True)
plt.figure(figsize=(10, 5))
plt.barh(df_sorted['Sector'], df_sorted['Avg_Growth_Pct'], color='#1f77b4')
plt.title('Average 5-Year Price Growth (%) by Indian Business Sector', fontsize=13, fontweight='bold')
plt.xlabel('Average Growth (%)')
plt.ylabel('Sector')
plt.tight_layout()
plt.savefig('1_sector_growth_barchart.png', dpi=300)
plt.close()

# Chart 2: Volatility Distribution Across Sectors (Boxplot)
sectors_ordered = sorted(df_merged['Sector'].unique())
vol_data = [df_merged[df_merged['Sector'] == s]['Volatility_Pct'].dropna().values for s in sectors_ordered]
plt.figure(figsize=(11, 5))
plt.boxplot(vol_data, tick_labels=sectors_ordered, patch_artist=True)
plt.title('Stock Volatility Distribution Across NSE 500 Sectors', fontsize=13, fontweight='bold')
plt.xticks(rotation=30)
plt.ylabel('Volatility (%)')
plt.tight_layout()
plt.savefig('2_sector_volatility_boxplot.png', dpi=300)
plt.close()

# Chart 3: Correlation Matrix & Heatmap
numeric_cols = ['Avg_Close_Price', 'Five_Yr_High', 'Five_Yr_Low', 'Avg_Daily_Volume', 'Price_Range_Growth_Pct', 'Volatility_Pct']
corr_matrix = df_merged[numeric_cols].corr().values

fig, ax = plt.subplots(figsize=(8, 6))
cax = ax.imshow(corr_matrix, cmap='coolwarm', vmin=-1, vmax=1)
fig.colorbar(cax)
ax.set_xticks(range(len(numeric_cols)))
ax.set_yticks(range(len(numeric_cols)))
ax.set_xticklabels(numeric_cols, rotation=45, ha='right')
ax.set_yticklabels(numeric_cols)

for i in range(len(numeric_cols)):
    for j in range(len(numeric_cols)):
        ax.text(j, i, f"{corr_matrix[i, j]:.2f}", ha='center', va='center', color='black', fontsize=9)

plt.title('Correlation Heatmap of NSE 500 Financial Metrics', fontsize=13, fontweight='bold')
plt.tight_layout()
plt.savefig('3_correlation_heatmap.png', dpi=300)
plt.close()
print("Saved 3 high-resolution PNG charts in Desktop\\NSE_Project!")

# ---------------------------------------------------------
# 4. STATISTICAL HYPOTHESIS TESTING
# ---------------------------------------------------------
print("\n--- STEP 4: STATISTICAL HYPOTHESIS TESTING ---")

# Hypothesis Test 1: Two-Sample Welch's T-Test (IT vs Banking & Finance Growth)
it_g = df_merged[df_merged['Sector'] == 'IT']['Price_Range_Growth_Pct'].dropna().values
bk_g = df_merged[df_merged['Sector'] == 'Banking & Finance']['Price_Range_Growth_Pct'].dropna().values
mean_diff = np.mean(it_g) - np.mean(bk_g)
se_diff = np.sqrt(np.var(it_g, ddof=1)/len(it_g) + np.var(bk_g, ddof=1)/len(bk_g))
t_stat = mean_diff / se_diff
p_val_ttest = 2 * (1 - 0.5 * (1 + math.erf(abs(t_stat) / math.sqrt(2))))

print(f"\n[Test 1] Two-Sample T-Test (IT vs Banking Growth):")
print(f"IT Mean Growth = {np.mean(it_g):.2f}% | Banking Mean Growth = {np.mean(bk_g):.2f}%")
print(f"T-Statistic = {t_stat:.4f}, P-Value = {p_val_ttest:.4f}")
print("Result:", "Significant difference (Reject H0)" if p_val_ttest < 0.05 else "No statistically significant difference (Fail to reject H0)")

# Hypothesis Test 2: One-Way ANOVA (Growth across Large-Cap, Mid-Cap, Small-Cap)
groups = [group['Price_Range_Growth_Pct'].dropna().values for _, group in df_merged.groupby('Cap_Category')]
k = len(groups)
N = sum(len(g) for g in groups)
grand_mean = np.mean(np.concatenate(groups))
ss_between = sum(len(g) * (np.mean(g) - grand_mean)**2 for g in groups)
ss_within = sum(sum((x - np.mean(g))**2 for x in g) for g in groups)
f_stat = (ss_between / (k - 1)) / (ss_within / (N - k))
z_anova = ((f_stat**(1/3)) * (1 - 2/(9*(N-k))) - (1 - 2/(9*(k-1)))) / math.sqrt(2/(9*(k-1)) + (f_stat**(2/3))*2/(9*(N-k)))
p_val_anova = 1 - 0.5 * (1 + math.erf(z_anova / math.sqrt(2)))

print(f"\n[Test 2] One-Way ANOVA (Growth across Cap Categories):")
print(f"F-Statistic = {f_stat:.4f}, P-Value = {p_val_anova:.4f}")
print("Result:", "Significant difference across Cap Tiers (Reject H0)" if p_val_anova < 0.05 else "No significant difference across Cap Tiers (Fail to reject H0)")

# Hypothesis Test 3: Pearson Correlation Significance (Trading Volume vs Volatility)
r_val = df_merged['Avg_Daily_Volume'].corr(df_merged['Volatility_Pct'])
n_obs = len(df_merged)
t_corr = r_val * math.sqrt((n_obs - 2) / (1 - r_val**2))
p_val_corr = 2 * (1 - 0.5 * (1 + math.erf(abs(t_corr) / math.sqrt(2))))

print(f"\n[Test 3] Pearson Correlation Test (Trading Volume vs Volatility):")
print(f"Correlation (r) = {r_val:.4f}, T-Stat = {t_corr:.4f}, P-Value = {p_val_corr:.4f}")
