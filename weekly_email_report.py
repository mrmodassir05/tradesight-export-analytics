import os
import smtplib
import pandas as pd
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.base import MIMEBase
from email import encoders
from datetime import datetime

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

def build_weekly_report():
    kpis = pd.read_csv(os.path.join(BASE_DIR, 'executive_8_kpis.csv'))
    countries = pd.read_csv(os.path.join(BASE_DIR, 'country_12_analysis.csv'))
    clients = pd.read_csv(os.path.join(BASE_DIR, 'client_profitability_ranking.csv')).head(10)

    html = f'''
    <html>
    <body style='font-family: Arial, sans-serif;'>
        <h2>TradeSight Export Analytics - Weekly Automated Report ({datetime.now().strftime('%Y-%m-%d')})</h2>
        <h3>1. Executive Summary (8 KPIs)</h3>
        {kpis.to_html(index=False)}
        <h3>2. 12-Country Export & FX Impact Performance</h3>
        {countries.to_html(index=False)}
        <h3>3. Top 10 Client Profitability Ranking</h3>
        {clients.to_html(index=False)}
    </body>
    </html>
    '''
    preview_path = os.path.join(BASE_DIR, 'weekly_email_preview.html')
    with open(preview_path, 'w', encoding='utf-8') as f:
        f.write(html)
    return html

def send_weekly_email():
    smtp_server = os.getenv('SMTP_SERVER', 'gmail.com')
    smtp_port = int(os.getenv('SMTP_PORT', '587'))
    sender_email = os.getenv('SMTP_USER', 'analytics@tradesight.com')
    sender_password = os.getenv('SMTP_PASS', 'app_password_placeholder')
    recipient_email = os.getenv('REPORT_RECIPIENT', 'leadership@tradesight.com')

    html_body = build_weekly_report()

    msg = MIMEMultipart()
    msg['From'] = sender_email
    msg['To'] = recipient_email
    msg['Subject'] = f"Weekly TradeSight Export Analytics & Compliance Report - {datetime.now().strftime('%Y-%m-%d')}"
    msg.attach(MIMEText(html_body, 'html'))

    for csv_name in ['executive_8_kpis.csv', 'country_12_analysis.csv']:
        csv_path = os.path.join(BASE_DIR, csv_name)
        if os.path.exists(csv_path):
            with open(csv_path, 'rb') as f:
                part = MIMEBase('application', 'octet-stream')
                part.set_payload(f.read())
            encoders.encode_base64(part)
            part.add_header('Content-Disposition', f'attachment; filename={csv_name}')
            msg.attach(part)

    try:
        server = smtplib.SMTP(smtp_server, smtp_port, timeout=10)
        server.starttls()
        server.login(sender_email, sender_password)
        server.send_message(msg)
        server.quit()
        print(f'Weekly report successfully sent to {recipient_email}')
    except Exception as exc:
        print(f'SMTP dispatch skipped in offline/demo mode ({exc}); HTML report saved to weekly_email_preview.html.')

if __name__ == '__main__':
    send_weekly_email()
