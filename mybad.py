import requests
from bs4 import BeautifulSoup
import time
import json
from datetime import datetime
import re

DISCORD_WEBHOOK_URL = "https://discord.com/api/webhooks/YOUR_ID/YOUR_TOKEN_HERE"
ITEM_URL = "https://backpack.tf/item/14845704077"

CHECK_INTERVAL_MINUTES = 180  # unnecessary check, I didn't know backpack.tf would block you for scraping, so I set it to 3 hours to be safe. but hey, cloudflare exists
HEADERS = {
    "User-Agent": "mybadscraper/1.0 (asey7337@gmail.com)"
}

previous_recent_entry = None

def send_discord_alert(title, description, color=0x00ff00):
    embed = {
        "title": title,
        "description": description,
        "color": color,
        "url": ITEM_URL,
        "timestamp": datetime.utcnow().isoformat(),
        "footer": {"text": "backpack.tf Item Monitor"}
    }
    payload = {"embeds": [embed]}
    try:
        r = requests.post(DISCORD_WEBHOOK_URL, json=payload)
        r.raise_for_status()
        print("Alert sent!")
    except Exception as e:
        print(f"Webhook error: {e}")

def get_most_recent_history_entry():
    try:
        r = requests.get(ITEM_URL, headers=HEADERS, timeout=20)
        if r.status_code == 403:
            print("403 Forbidden — backpack.tf blocked the request. What did you expect, moron?")
            return None
        r.raise_for_status()

        soup = BeautifulSoup(r.text, "html.parser")

        history_rows = soup.find_all("tr", attrs={"data-item-id": True})

        most_recent_tr = history_rows[0]

        date_text = ""
        profile_link = ""
        price_text = ""
        view_time = ""

        row_text = " ".join(most_recent_tr.stripped_strings)

        time_link = most_recent_tr.find("a", href=re.compile(r"time=\d+"))
        if time_link:
            view_time = time_link["href"].split("time=")[-1]
            try:
                dt = datetime.fromtimestamp(int(view_time))
                date_text = dt.strftime("%a %b %d %Y %H:%M:%S UTC")
            except:
                date_text = f"Time: {view_time}"

        profile_a = most_recent_tr.find("a", href=re.compile(r"^/profiles/"))
        if profile_a:
            profile_link = "https://backpack.tf" + profile_a["href"]

        price_span = most_recent_tr.find(string=re.compile(r"(for|sold|priced|~|keys|buds|usd|\$)", re.I))
        if price_span:
            price_text = price_span.strip()

        entry_summary = f"{date_text or row_text} | {profile_link} | {price_text}".strip()

        raw = str(most_recent_tr)[:300] + "..." if len(str(most_recent_tr)) > 300 else str(most_recent_tr)

        print(f"Extracted recent entry: {entry_summary}")
        return {"summary": entry_summary, "raw": raw, "date_text": date_text}

    except Exception as e:
        print(f"Fetch/parse error: {e}")
        return None


print(f"Monitoring {ITEM_URL} starting at {datetime.now()}")

while True:
    recent = get_most_recent_history_entry()

    if recent is None:
        time.sleep(CHECK_INTERVAL_MINUTES * 180)
        continue

    current_summary = recent["summary"]

    if previous_recent_entry is None:
        previous_recent_entry = current_summary
        print("Initial entry cached.")
    elif current_summary != previous_recent_entry:
        desc = (
            f"**NEW LAST SEEN**\n\n"
            f"Item: {ITEM_URL}\n"
            f"Date: {recent.get('date_text', 'Unknown')}\n"
            f"Profile: {recent.get('profile_link', 'N/A')}\n"
            f"Details: {recent.get('price_text', 'No price info')}\n\n"
            f"Previous known: {previous_recent_entry}\n"
            f"Detected at: {datetime.now().strftime('%Y-%m-%d %H:%M UTC')}"
        )
        send_discord_alert("<@244658338820915210> MEDIGUN TRACKED", desc, color=0xff9900)
        previous_recent_entry = current_summary

    time.sleep(CHECK_INTERVAL_MINUTES * 180)