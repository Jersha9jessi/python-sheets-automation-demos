import requests
from bs4 import BeautifulSoup
import pandas as pd
import gspread
from google.oauth2.service_account import Credentials

# 1. వెబ్‌సైట్ నుండి ప్రొడక్ట్స్ స్క్రేప్ చేయడం
url = "https://books.toscrape.com/"
res = requests.get(url, timeout=15)
res.encoding = "utf-8"
soup = BeautifulSoup(res.text, "html.parser")

products = []
for item in soup.select("article.product_pod"):
    title = item.h3.a["title"]
    price = item.select_one("p.price_color").get_text(strip=True)
    stock = item.select_one("p.instock.availability").get_text(strip=True)
    rating = item.p["class"][1]
    products.append({
        "Product_Title": title,
        "Price": price,
        "Availability": stock,
        "Rating": rating
    })

df = pd.DataFrame(products)

# 2. Google Sheets లో కొత్త ట్యాబ్ క్రియేట్ చేసి అప్‌డేట్ చేయడం
SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive"
]
creds = Credentials.from_service_account_file("credentials.json", scopes=SCOPES)
client = gspread.authorize(creds)

sh = client.open("Ad_Metrics_Demo")
tab_name = "Ecommerce_Products"

try:
    ws = sh.worksheet(tab_name)
except gspread.WorksheetNotFound:
    ws = sh.add_worksheet(title=tab_name, rows=100, cols=10)

ws.clear()
rows = [df.columns.tolist()] + df.values.tolist()
ws.update(rows, "A1")

ws.format("A1:D1", {
    "textFormat": {"bold": True},
    "backgroundColor": {"red": 0.9, "green": 0.94, "blue": 1.0}
})
ws.columns_auto_resize(0, 4)

print(f"Scraped {len(df)} products and saved to '{tab_name}' tab!")
