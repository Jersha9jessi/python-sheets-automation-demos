import requests
import pandas as pd
import gspread
from google.oauth2.service_account import Credentials

url = "https://nominatim.openstreetmap.org/search"
params = {
    "q": "restaurant in Hyderabad",
    "format": "json",
    "addressdetails": 1,
    "extratags": 1,
    "namedetails": 1,
    "limit": 30
}
headers = {"User-Agent": "AmudalaLeadsBot/1.0 (jerusha9jessi@gmail.com)"}

print("Fetching real business leads...")
res = requests.get(url, params=params, headers=headers, timeout=20)
res.raise_for_status()
data = res.json()

leads = []
for item in data:
    namedetails = item.get("namedetails") or {}
    extratags = item.get("extratags") or {}
    display = item.get("display_name", "")

    name = namedetails.get("name") or display.split(",")[0].strip()
    phone = extratags.get("phone") or extratags.get("contact:phone") or "N/A"
    website = extratags.get("website") or extratags.get("contact:website") or "N/A"

    leads.append({
        "Business_Name": name,
        "Category": item.get("type", "restaurant").title(),
        "Phone": phone,
        "Website": website,
        "Address": display
    })

df = pd.DataFrame(leads).drop_duplicates(subset=["Business_Name"])

SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive"
]
creds = Credentials.from_service_account_file("credentials.json", scopes=SCOPES)
client = gspread.authorize(creds)

sh = client.open("Ad_Metrics_Demo")
tab_name = "Business_Leads"

try:
    ws = sh.worksheet(tab_name)
except gspread.WorksheetNotFound:
    ws = sh.add_worksheet(title=tab_name, rows=100, cols=10)

ws.clear()
rows = [df.columns.tolist()] + df.values.tolist()
ws.update(rows, "A1")

# A నుండి E వరకు టెక్స్ట్ అదే బాక్స్ లో కింద లైన్ లోకి వచ్చేలా WRAP
ws.format("A1:E50", {"wrapStrategy": "WRAP", "verticalAlignment": "TOP"})
ws.format("A1:E1", {
    "textFormat": {"bold": True},
    "backgroundColor": {"red": 0.9, "green": 0.94, "blue": 1.0}
})

# A-D ఆటో-సైజ్, E (Address) కు 320px వెడల్పు
ws.columns_auto_resize(0, 4)
sh.batch_update({
    "requests": [{
        "updateDimensionProperties": {
            "range": {
                "sheetId": ws.id,
                "dimension": "COLUMNS",
                "startIndex": 4,
                "endIndex": 5
            },
            "properties": {"pixelSize": 320},
            "fields": "pixelSize"
        }
    }]
})

print(f"Saved {len(df)} leads with full wrapped addresses to '{tab_name}'!")
