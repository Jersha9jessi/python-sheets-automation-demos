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

CITIES = [
    "London", "Toronto", "Sydney", "Dubai", "New York",
    "Bengaluru", "Mumbai", "Singapore", "Melbourne", "Austin",
    "Chicago", "Manchester", "Dublin", "Pune", "Delhi",
    "Chennai", "Hyderabad", "Vancouver", "Berlin", "Amsterdam"
]
CATEGORIES = [
    "dental clinic", "dentist", "law firm",
    "accounting", "gym", "marketing agency"
]
ALL_QUERIES = [f"{cat} in {city}" for city in CITIES for cat in CATEGORIES]

def has_valid_mx(email):
    local = email.split("@")[0].lower()
    skip_prefixes = (
        "book", "booking", "bookings", "reservation", "reservations",
        "noreply", "no-reply", "donotreply", "support", "help",
        "careers", "jobs", "hr", "privacy", "legal", "webmaster"
    )
    if any(local == p or local.startswith(p + ".") or "reservation" in local or "booking" in local for p in skip_prefixes):
        return False
    domain = email.split("@")[-1].lower()
    bad_domains = ("example.com", "sentry.io", "wixpress.com", "domain.com", "email.com", "godaddy.com")
    if any(b in domain for b in bad_domains) or domain.endswith((".png", ".jpg", ".webp", ".js", ".css")):
        return False
    try:
        r = dns.resolver.Resolver(configure=False)
        r.nameservers = ["8.8.8.8", "1.1.1.1"]
        r.resolve(domain, "MX", lifetime=4)
        return True
    except Exception:
        return False

def find_website_email(url):
    if not url.startswith("http"):
        url = "https://" + url
    candidates = set()
    try:
        res = requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=7)
        candidates.update(EMAIL_RE.findall(res.text))
        soup = BeautifulSoup(res.text, "html.parser")
        for a in soup.find_all("a", href=True):
            h = a["href"].lower()
            if h.startswith("mailto:"):
                candidates.add(h.replace("mailto:", "").split("?")[0].strip())
            elif "contact" in h and not h.startswith(("mailto:", "tel:")):
                try:
                    c_res = requests.get(urljoin(url, a["href"]), headers={"User-Agent": "Mozilla/5.0"}, timeout=6)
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

start_idx = (datetime.now().timetuple().tm_yday * 5) % len(ALL_QUERIES)
rotated_queries = ALL_QUERIES[start_idx:] + ALL_QUERIES[:start_idx]

new_leads = []
TARGET_DAILY = 15

for query in rotated_queries[:40]:
    if len(new_leads) >= TARGET_DAILY:
        break
    print(f"Searching: {query}")
    try:
        osm_res = requests.get(
            "https://nominatim.openstreetmap.org/search",
            params={"q": query, "format": "json", "extratags": 1, "namedetails": 1, "limit": 40},
            headers=HEADERS,
            timeout=15
        ).json()
    except Exception:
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
            print(f"Verified ({len(new_leads)}/{TARGET_DAILY}): {name} -> {email}")
    time.sleep(1)

if new_leads and APP_PASSWORD:
    imap = imaplib.IMAP4_SSL("imap.gmail.com")
    imap.login(GMAIL_USER, APP_PASSWORD)
    for lead in new_leads:
        msg = EmailMessage()
        msg["From"] = f"Amudala Ramesh <{GMAIL_USER}>"
        msg["To"] = lead["email"]
        msg["Subject"] = f"Quick spreadsheet & data automation idea for {lead['name']}"
        msg.set_content(f"""Hi {lead['name']} Team,

Do you or your staff still spend manual hours each week updating Excel/Google Sheets, cleaning leads, or tracking competitor pricing online?

I build lightweight Python automations that extract web/report data and update your Google Sheets automatically every morning—no expensive software subscriptions needed.

Live demo & code: https://github.com/Jersha9jessi/python-sheets-automation-demos

If you share any repetitive spreadsheet or data task you want automated, I'll build a free 1-tab working sample for {lead['name']} in 24 hours.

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
