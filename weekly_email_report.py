import os
import smtplib
import pandas as pd
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from datetime import datetime

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
OUTPUT_DIR = os.path.join(BASE_DIR, "output")

def send_weekly_email(dry_run=True):
    kpi_path = os.path.join(OUTPUT_DIR, "executive_8_kpis.csv")
    country_path = os.path.join(OUTPUT_DIR, "country_12_analysis.csv")
    if not os.path.exists(kpi_path):
        raise FileNotFoundError("Run tradesight_export_analytics.py first.")

    df_kpi = pd.read_csv(kpi_path)
    df_country = pd.read_csv(country_path).head(12)

    html = f"""<html><body>
    <h2>TradeSight Weekly Export Analytics Report ({datetime.now().strftime('%d %b %Y')})</h2>
    <h3>8 Executive KPIs</h3>{df_kpi.to_html(index=False)}
    <h3>12-Country Export Performance</h3>{df_country.to_html(index=False)}
    </body></html>"""

    preview_path = os.path.join(OUTPUT_DIR, "weekly_email_preview.html")
    with open(preview_path, "w", encoding="utf-8") as f:
        f.write(html)

    sender = os.getenv("SMTP_USER", "analytics@tradesight.com")
    password = os.getenv("SMTP_PASS", "")
    recipient = os.getenv("REPORT_RECIPIENT", "leadership@tradesight.com")

    if dry_run or not password:
        print(f"Weekly email report generated at {preview_path}")
        return

    msg = MIMEMultipart()
    msg["From"] = sender
    msg["To"] = recipient
    msg["Subject"] = "Weekly TradeSight Export Analytics Summary"
    msg.attach(MIMEText(html, "html"))

    with smtplib.SMTP("gmail.com", 587) as server:
        server.starttls()
        server.login(sender, password)
        server.send_message(msg)
    print("Weekly report emailed!")

if __name__ == "__main__":
    send_weekly_email(dry_run=True)
