import re
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin
import pandas as pd
import gspread
from google.oauth2.service_account import Credentials

HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
EMAIL_RE = re.compile(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}")
PHONE_RE = re.compile(r"(?:\+?\d{1,3}[\s-]?)?(?:\(?\d{2,4}\)?[\s-]?)?\d{3,5}[\s-]?\d{4,6}")

def clean_emails(raw_emails):
    bad = ("example.com", "sentry.io", "wixpress.com", ".png", ".jpg", ".jpeg", ".webp")
    return sorted({e.lower() for e in raw_emails if not any(b in e.lower() for b in bad)})

def scrape_site_contacts(url):
    if not url.startswith("http"):
        url = "https://" + url
    emails, phones = set(), set()
    try:
        res = requests.get(url, headers=HEADERS, timeout=12)
        text = res.text
        emails.update(clean_emails(EMAIL_RE.findall(text)))
        soup = BeautifulSoup(text, "html.parser")
        for a in soup.find_all("a", href=True):
            href = a["href"].lower()
            if href.startswith("mailto:"):
                emails.update(clean_emails([href.replace("mailto:", "").split("?")[0]]))
            elif href.startswith("tel:"):
                phones.add(href.replace("tel:", "").strip())
            elif "contact" in href and not href.startswith("mailto:") and not href.startswith("tel:"):
                try:
                    c_url = urljoin(url, a["href"])
                    c_res = requests.get(c_url, headers=HEADERS, timeout=10)
                    emails.update(clean_emails(EMAIL_RE.findall(c_res.text)))
                    c_soup = BeautifulSoup(c_res.text, "html.parser")
                    for ca in c_soup.find_all("a", href=True):
                        if ca["href"].lower().startswith("mailto:"):
                            emails.update(clean_emails([ca["href"].replace("mailto:", "").split("?")[0]]))
                        elif ca["href"].lower().startswith("tel:"):
                            phones.add(ca["href"].replace("tel:", "").strip())
                    break
                except Exception:
                    pass
        if not phones:
            for p in PHONE_RE.findall(soup.get_text(" ", strip=True)):
                digits = re.sub(r"\D", "", p)
                if 10 <= len(digits) <= 13:
                    phones.add(p.strip())
                    if len(phones) >= 3:
                        break
        return ", ".join(sorted(emails)) or "Not found", ", ".join(sorted(phones)[:3]) or "Not found", "OK"
    except Exception as e:
        return "Error", "Error", str(e)[:40]

# 1. Google Sheets నుండి Business_Leads వెబ్‌సైట్లు చదవడం
SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive"
]
creds = Credentials.from_service_account_file("credentials.json", scopes=SCOPES)
client = gspread.authorize(creds)
sh = client.open("Ad_Metrics_Demo")

leads_ws = sh.worksheet("Business_Leads")
records = leads_ws.get_all_records()

targets = [
    {"Business_Name": r["Business_Name"], "Website": r["Website"]}
    for r in records
    if r.get("Website") and r["Website"] != "N/A"
]

# ఒకవేళ Business_Leads లో వెబ్‌సైట్లు తక్కువ ఉంటే, శాంపిల్‌గా కొన్ని రియల్ సైట్లు యాడ్ చేస్తాము
if len(targets) < 3:
    targets.extend([
        {"Business_Name": "Scrapy Official", "Website": "https://scrapy.org"},
        {"Business_Name": "Real Python", "Website": "https://realpython.com"},
    ])

results = []
for t in targets[:15]:
    print(f"Checking {t['Business_Name']} ({t['Website']}) ...")
    em, ph, status = scrape_site_contacts(t["Website"])
    results.append({
        "Business_Name": t["Business_Name"],
        "Website": t["Website"],
        "Emails_Found": em,
        "Phones_Found": ph,
        "Status": status
    })

df = pd.DataFrame(results)

# 2. 'Client_Contacts' ట్యాబ్ లో సేవ్ చేయడం
tab_name = "Client_Contacts"
try:
    ws = sh.worksheet(tab_name)
except gspread.WorksheetNotFound:
    ws = sh.add_worksheet(title=tab_name, rows=100, cols=10)

ws.clear()
rows = [df.columns.tolist()] + df.values.tolist()
ws.update(rows, "A1")

ws.format("A1:E50", {"wrapStrategy": "WRAP", "verticalAlignment": "TOP"})
ws.format("A1:E1", {
    "textFormat": {"bold": True},
    "backgroundColor": {"red": 0.9, "green": 0.94, "blue": 1.0}
})
ws.columns_auto_resize(0, 5)

print(f"Done! Saved {len(df)} contact rows to '{tab_name}' tab.")
