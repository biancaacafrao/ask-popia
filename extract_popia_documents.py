import os
import re
import time
import hashlib
from urllib.parse import urljoin, urlparse
import requests
from bs4 import BeautifulSoup

PAGES = [
    "https://inforegulator.org.za/popia/",
    "https://inforegulator.org.za/popia-forms/",
    "https://inforegulator.org.za/guidance-notes/",
    "https://inforegulator.org.za/codes-of-conducts/",
]
ALLOWED_HOST = "inforegulator.org.za"
OUTPUT_DIR = "popia_corpus"
os.makedirs(OUTPUT_DIR, exist_ok=True)

session = requests.Session()
session.headers["User-Agent"] = "popia-rag-learning-project (personal, non-commercial)"

pdf_urls = set()
for page in PAGES:
    resp = session.get(page, timeout=15)
    if not resp.ok:
        print(f"[skip] {page} -> HTTP {resp.status_code}")
        continue
    soup = BeautifulSoup(resp.text, "html.parser")
    for link in soup.find_all("a", href=True):
        url = urljoin(page, link["href"])
        parsed = urlparse(url)
        if parsed.path.lower().endswith(".pdf") and parsed.hostname and parsed.hostname.endswith(ALLOWED_HOST):
            pdf_urls.add(url)
    time.sleep(1)

print(f"Found {len(pdf_urls)} unique PDFs. Downloading...")

for url in sorted(pdf_urls):
    name = os.path.basename(urlparse(url).path)
    name = re.sub(r"[^a-zA-Z0-9._-]", "_", name)
    tag = hashlib.sha1(url.encode()).hexdigest()[:8]
    filepath = os.path.join(OUTPUT_DIR, f"{tag}_{name}")
    if os.path.exists(filepath):
        continue

    r = session.get(url, timeout=30)
    if not r.ok or not r.content.startswith(b"%PDF"):
        print(f"[fail] {url} -> HTTP {r.status_code}, not a PDF")
        continue
    with open(filepath, "wb") as f:
        f.write(r.content)
    print(f"Saved: {filepath}")
    time.sleep(1)