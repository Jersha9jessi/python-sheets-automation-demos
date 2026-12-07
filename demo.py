import pandas as pd
import gspread
from google.oauth2.service_account import Credentials
from datetime import datetime

SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive"
]
creds = Credentials.from_service_account_file("credentials.json", scopes=SCOPES)
client = gspread.authorize(creds)

sh = client.open("Ad_Metrics_Demo")
sheet = sh.sheet1

raw_data = [
    {"date": "2026-12-06", "platform": "Meta Ads", "campaign": "Winter_Sale", "spend": 4500, "clicks": 320, "revenue": 18000},
    {"date": "2026-12-06", "platform": "Google Ads", "campaign": "Brand_Search", "spend": 3200, "clicks": 410, "revenue": 14400},
    {"date": "2026-12-06", "platform": "LinkedIn Ads", "campaign": "B2B_Leads", "spend": 6000, "clicks": 95, "revenue": 21000},
]

df = pd.DataFrame(raw_data)
df["CPC"] = (df["spend"] / df["clicks"]).round(2)
df["ROAS"] = (df["revenue"] / df["spend"]).round(2)
df["last_updated"] = datetime.now().strftime("%d-%b %I:%M %p")

sheet.clear()
rows = [df.columns.tolist()] + df.values.tolist()
sheet.update(rows, "A1")

# అన్ని కాలమ్స్ (A నుండి I వరకు) హెడర్ ఫార్మాట్ & ఆటో-సైజ్
sheet.format("A1:I1", {
    "textFormat": {"bold": True},
    "backgroundColor": {"red": 0.9, "green": 0.94, "blue": 1.0}
})
sheet.columns_auto_resize(0, 9)

print("Google Sheet updated successfully!")
