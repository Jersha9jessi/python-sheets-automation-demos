import pandas as pd
import gspread
from google.oauth2.service_account import Credentials

agencies = [
    {"Agency_Name": "Wingman Brandworks", "Email": "bharani.chitturi@wingmanbrandworks.com", "Status": "Pending"},
    {"Agency_Name": "Digital Mojo", "Email": "info@digitalmojo.in", "Status": "Pending"},
    {"Agency_Name": "Digital Marketing TenX", "Email": "info@digitalmarketingtenx.com", "Status": "Pending"},
    {"Agency_Name": "Mugdha Creatives", "Email": "info@mugdhacreatives.com", "Status": "Pending"},
    {"Agency_Name": "FruitBowl Digital", "Email": "hello@fruitbowldigital.com", "Status": "Pending"},
    {"Agency_Name": "Digital i360", "Email": "info@digitali360.com", "Status": "Pending"},
    {"Agency_Name": "Brandingnuts", "Email": "sales@brandingnuts.com", "Status": "Pending"},
    {"Agency_Name": "Geekschip", "Email": "info@geekschip.com", "Status": "Pending"},
    {"Agency_Name": "Social DNA", "Email": "aditya@socialdna.in", "Status": "Pending"},
    {"Agency_Name": "Emblix Solutions", "Email": "marketing@emblixsolutions.net", "Status": "Pending"},
    {"Agency_Name": "Web Rocz", "Email": "info@webrocz.com", "Status": "Pending"},
    {"Agency_Name": "Vihaan Digitals", "Email": "sales@vihaandigitals.com", "Status": "Pending"},
]

df = pd.DataFrame(agencies)

SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive"
]
creds = Credentials.from_service_account_file("credentials.json", scopes=SCOPES)
client = gspread.authorize(creds)

sh = client.open("Ad_Metrics_Demo")
tab_name = "Outreach_Leads"

try:
    ws = sh.worksheet(tab_name)
except gspread.WorksheetNotFound:
    ws = sh.add_worksheet(title=tab_name, rows=100, cols=5)

ws.clear()
rows = [df.columns.tolist()] + df.values.tolist()
ws.update(rows, "A1")

ws.format("A1:C50", {"wrapStrategy": "WRAP", "verticalAlignment": "TOP"})
ws.format("A1:C1", {
    "textFormat": {"bold": True},
    "backgroundColor": {"red": 0.9, "green": 0.94, "blue": 1.0}
})
ws.columns_auto_resize(0, 3)

print(f"Loaded {len(df)} verified agencies into '{tab_name}' tab!")
