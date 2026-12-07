import os
import re
import time
import imaplib
from datetime import datetime
from email.message import EmailMessage
from urllib.parse import urljoin
import requests
from bs4 import BeautifulSoup
import dns.resolver
import gspread
from google.oauth2.service_account import Credentials

GMAIL_USER = "jerusha9jessi@gmail.com"
APP_PASSWORD = os.environ.get("GMAIL_APP_PASSWORD", "").replace(" ", "")
HEADERS = {"User-Agent": "AmudalaOutreachBot/1.0 (jerusha9jessi@gmail.com)"}
EMAIL_RE = re.compile(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}")

SEARCH_ROTATION = [
    "marketing agency in Bengaluru",
    "digital agency in Mumbai",
    "marketing agency in London",
    "digital agency in Dubai",
    "marketing agency in Toronto",
    "advertising agency in Delhi",
    "software company in Pune",
    "marketing agency in New York",
    "advertising agency in Sydney",
    "digital agency in Singapore",
    "marketing agency in Chennai",
    "digital agency in Manchester",
    "marketing agency in Austin",
    "marketing agency in Melbourne",
    "advertising agency in Vancouver",
    "web design in Hyderabad",
]

def has_valid_mx(email):
    domain = email.split("@")[-1].lower()
    bad_domains = ("example.com", "sentry.io", "wixpress.com", "domain.com", "email.com")
    if any(b in domain for b in bad_domains) or domain.endswith((".png", ".jpg", ".webp", ".js", ".css")):
        return False
    try:
        dns.resolver.resolve(domain, "MX", lifetime=4)
        return True
    except Exception:
        return False

def find_website_email(url):
    if not url.startswith("http"):
        url = "https://" + url
    candidates = set()
    try:
        res = requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=8)
        candidates.update(EMAIL_RE.findall(res.text))
        soup = BeautifulSoup(res.text, "html.parser")
        for a in soup.find_all("a", href=True):
            h = a["href"].lower()
            if h.startswith("mailto:"):
                candidates.add(h.replace("mailto:", "").split("?")[0].strip())
            elif "contact" in h and not h.startswith(("mailto:", "tel:")):
                try:
                    c_res = requests.get(urljoin(url, a["href"]), headers={"User-Agent": "Mozilla/5.0"}, timeout=7)
                    candidates.update(EMAIL_RE.findall(c_res.text))
                    break
                except Exception:
                    pass
    except Exception:
        return None
    for em in sorted({c.lower() for c in candidates}):
        if has_valid_mx(em):
            return em
    return None

SCOPES = ["https://www.googleapis.com/auth/spreadsheets", "https://www.googleapis.com/auth/drive"]
creds = Credentials.from_service_account_file("credentials.json", scopes=SCOPES)
client = gspread.authorize(creds)
ws = client.open("Ad_Metrics_Demo").worksheet("Outreach_Leads")

existing_rows = ws.get_all_records()
seen_emails = {str(r.get("Email", "")).lower().strip() for r in existing_rows}

start_idx = datetime.now().timetuple().tm_yday % len(SEARCH_ROTATION)
rotated_queries = SEARCH_ROTATION[start_idx:] + SEARCH_ROTATION[:start_idx]

new_leads = []
TARGET_DAILY = 15

for query in rotated_queries:
    if len(new_leads) >= TARGET_DAILY:
        break
    print(f"Searching: {query}")
    try:
        osm_res = requests.get(
            "https://nominatim.openstreetmap.org/search",
            params={"q": query, "format": "json", "extratags": 1, "namedetails": 1, "limit": 50},
            headers=HEADERS,
            timeout=20
        ).json()
    except Exception as e:
        print(f"Skip query {query}: {e}")
        continue

    for item in osm_res:
        if len(new_leads) >= TARGET_DAILY:
            break
        extratags = item.get("extratags") or {}
        website = extratags.get("website") or extratags.get("contact:website")
        if not website:
            continue
        name = (item.get("namedetails") or {}).get("name") or item.get("display_name", "").split(",")[0].strip()
        email = find_website_email(website)
        if email and email not in seen_emails:
            seen_emails.add(email)
            new_leads.append({"name": name, "email": email})
            print(f"Verified lead ({len(new_leads)}/{TARGET_DAILY}): {name} -> {email}")
    time.sleep(1)

if new_leads and APP_PASSWORD:
    imap = imaplib.IMAP4_SSL("imap.gmail.com")
    imap.login(GMAIL_USER, APP_PASSWORD)
    for lead in new_leads:
        msg = EmailMessage()
        msg["From"] = f"Amudala Ramesh <{GMAIL_USER}>"
        msg["To"] = lead["email"]
        msg["Subject"] = f"Quick automation idea for {lead['name']}"
        msg.set_content(f"""Hi {lead['name']} Team,

Do you still spend manual hours each week updating client spreadsheets or pulling web/ad data into Google Sheets?

I build lightweight Python & Google Sheets automations that run daily in the cloud—no expensive SaaS tools needed.

Live demo & code: https://github.com/Jersha9jessi/python-sheets-automation-demos

Send me any sample CSV or website and I'll build a free 1-tab prototype for {lead['name']} in 24 hours.

Best regards,
Amudala Ramesh
Python Web Scraping & Data Automation Developer
""")
        imap.append("[Gmail]/Drafts", "", imaplib.Time2Internaldate(time.time()), msg.as_bytes())
        ws.append_row([lead["name"], lead["email"], "Drafted"])
        time.sleep(1)
    imap.logout()
    print(f"Created {len(new_leads)} verified Gmail drafts!")
else:
    print(f"Found {len(new_leads)} new leads.")
