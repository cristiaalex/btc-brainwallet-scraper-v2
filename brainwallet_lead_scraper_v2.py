import re
import csv
import time
import requests
from bs4 import BeautifulSoup
from urllib.parse import quote

# -------------------------------
# CONFIGURATION
# -------------------------------

SEARCH_KEYWORDS = [
    "lost brainwallet bitcoin", "forgot brainwallet passphrase",
    "partial brainwallet seed", "recover btc wallet phrase",
    "forgot bitcoin password site:bitcointalk.org",
    "brainwallet lost site:pastebin.com",
    "forgot bitcoin passphrase", "lost my bitcoin address",
    "help me recover brainwallet", "bitcoin 2010 lost phrase",
    "forgot my btc brainwallet", "brainwallet recovery help",
    "brainwallet seed lost", "can't remember brainwallet words",
    "forgot bitcoin wallet key", "lost passphrase btc",
    "recover brainwallet site:bitcointalk.org",
    "recover lost brainwallet seed site:pastebin.com",
    "lost my btc private key phrase", "forgot bitcoin password site:archive.org",
    "brainwallet forum lost passphrase", "forgot btc mnemonic",
    "forgot btc wallet phrase", "lost my bitcoin brain wallet",
    "forgot phrase brainwallet site:bitcointalk.org",
    "help recover bitcoin phrase", "forgot brain wallet seed",
    "recover old brainwallet", "forgot btc paper wallet phrase"
]

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"
}

BTC_REGEX = re.compile(r"[13][a-km-zA-HJ-NP-Z1-9]{25,34}")
OUTPUT_FILE = "brainwallet_leads.csv"

# -------------------------------
# FUNCTION: DuckDuckGo Search
# -------------------------------
def duckduckgo_search(query, max_results=10):
    url = f"https://duckduckgo.com/html/?q={quote(query)}"
    try:
        resp = requests.get(url, headers=HEADERS, timeout=10)
        soup = BeautifulSoup(resp.text, "html.parser")
        links = []
        for a in soup.find_all("a", class_="result__a", href=True):
            if a['href'].startswith("http") and "duckduckgo" not in a['href']:
                links.append(a['href'])
        return links[:max_results]
    except:
        return []

# -------------------------------
# FUNCTION: Extract Leads from URL
# -------------------------------
def extract_leads(url):
    leads = []
    try:
        resp = requests.get(url, headers=HEADERS, timeout=10)
        text = resp.text
        addresses = BTC_REGEX.findall(text)
        if addresses:
            soup = BeautifulSoup(text, "html.parser")
            paragraphs = soup.get_text()
            context = " ".join(paragraphs.split()[:300])
            leads.append({
                "url": url,
                "addresses": ", ".join(set(addresses)),
                "context": context[:500]
            })
    except Exception as e:
        print(f"[!] Error fetching {url}: {e}")
    return leads

# -------------------------------
# FUNCTION: Direct Bitcointalk Scraper
# -------------------------------
def scrape_bitcointalk():
    leads = []
    BASE_URL = "https://bitcointalk.org/index.php?board=67.0"  # Technical Support section
    try:
        resp = requests.get(BASE_URL, headers=HEADERS, timeout=10)
        soup = BeautifulSoup(resp.text, "html.parser")
        topic_links = []
        for a in soup.find_all("a", href=True):
            if "topic=" in a['href'] and "brainwallet" in a.text.lower():
                topic_links.append("https://bitcointalk.org/" + a['href'].replace("./", ""))
        for link in topic_links:
            print(f"   -> Direct scan {link}")
            results = extract_leads(link)
            if results:
                leads.extend(results)
    except Exception as e:
        print(f"[!] Error scraping Bitcointalk: {e}")
    return leads

# -------------------------------
# MAIN SCRIPT
# -------------------------------
all_leads = []

print("[+] Starting search for potential lost brainwallet leads...\n")

# 1. Search DuckDuckGo for each keyword
for keyword in SEARCH_KEYWORDS:
    print(f"[+] Searching for: {keyword}")
    links = duckduckgo_search(keyword, max_results=15)
    for link in links:
        print(f"   -> Scanning {link}")
        results = extract_leads(link)
        if results:
            all_leads.extend(results)
        time.sleep(1)  # prevent rate limits

# 2. Direct scrape Bitcointalk technical support section
print("\n[+] Directly scanning Bitcointalk forum...")
bitcointalk_leads = scrape_bitcointalk()
all_leads.extend(bitcointalk_leads)

# 3. Save all results to CSV
with open(OUTPUT_FILE, "w", newline="", encoding="utf-8") as csvfile:
    fieldnames = ["url", "addresses", "context"]
    writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
    writer.writeheader()
    for lead in all_leads:
        writer.writerow(lead)

print(f"\n[✓] Scan complete. Leads saved to {OUTPUT_FILE}")
print(f"[i] Total leads found: {len(all_leads)}")
