# Python Web Scraping & Google Sheets Automation

Automated Python pipelines that extract live data, transform KPIs with Pandas, and publish formatted reports directly to Google Sheets.

## Scripts Included
1. **Ad Metrics Pipeline (`demo.py`)**: Calculates CPC and ROAS from ad spend data and updates a formatted Google Sheet with timestamps.
2. **E-Commerce Scraper (`scrape_to_sheet.py`)**: Scrapes product titles, prices, availability, and ratings using `requests` & `BeautifulSoup` and syncs to Google Sheets.
3. **Business Leads Extractor (`leads_to_sheet.py`)**: Fetches real business leads (name, category, phone, website, full address) via OpenStreetMap Nominatim API and formats wrapped rows in Google Sheets.

## Tech Stack
- Python, Pandas, Requests, BeautifulSoup4, gspread, Google Sheets & Drive APIs
