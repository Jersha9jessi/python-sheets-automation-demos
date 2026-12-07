import os
import time
import imaplib
from email.message import EmailMessage
import gspread
from google.oauth2.service_account import Credentials

GMAIL_USER = "jerusha9jessi@gmail.com"
APP_PASSWORD = os.environ.get("GMAIL_APP_PASSWORD", "").replace(" ", "")

if not APP_PASSWORD:
    raise ValueError("Set GMAIL_APP_PASSWORD first!")

# 1. Google Sheet నుండి Pending ఏజెన్సీలను చదవడం
SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive"
]
creds = Credentials.from_service_account_file("credentials.json", scopes=SCOPES)
client = gspread.authorize(creds)
ws = client.open("Ad_Metrics_Demo").worksheet("Outreach_Leads")
rows = ws.get_all_records()

# 2. Gmail IMAP కనెక్షన్ (Drafts లో సేవ్ చేయడానికి)
imap = imaplib.IMAP4_SSL("imap.gmail.com")
imap.login(GMAIL_USER, APP_PASSWORD)

drafted_count = 0
for idx, row in enumerate(rows, start=2):
    if row.get("Status") != "Pending":
        continue

    agency = row["Agency_Name"]
    to_email = row["Email"]

    msg = EmailMessage()
    msg["From"] = f"Amudala Ramesh <{GMAIL_USER}>"
    msg["To"] = to_email
    msg["Subject"] = f"Quick question about {agency}'s weekly ad reporting"
    msg.set_content(f"""Hi {agency} Team,

Do your account managers still spend manual hours every week exporting Meta/Google Ads data into Google Sheets or Looker Studio?

I built a lightweight Python automation that pulls campaign metrics, calculates CPC/ROAS, and updates client Google Sheets automatically on a daily schedule—no expensive SaaS tools needed.

Live demo & code: https://github.com/Jersha9jessi/python-sheets-automation-demos

If you'd like, send me a sample CSV or dummy report and I'll build a free 1-tab automated prototype for {agency} in 24 hours so your team can test it.

Best regards,
Amudala Ramesh
Python Web Scraping & Data Automation Developer
""")

    imap.append("[Gmail]/Drafts", "", imaplib.Time2Internaldate(time.time()), msg.as_bytes())
    ws.update_cell(idx, 3, "Drafted")
    drafted_count += 1
    print(f"Draft created for {agency} ({to_email})")
    time.sleep(1)

imap.logout()
print(f"Done! Created {drafted_count} personalized drafts in your Gmail.")
