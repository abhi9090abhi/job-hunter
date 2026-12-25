import urllib.request
import urllib.parse
import xml.etree.ElementTree as ET
import json
import re
import html
from datetime import datetime, timezone
from concurrent.futures import ThreadPoolExecutor

# ==========================================
# FUTURE UPGRADE: यहाँ OpenRouter API Key डालते ही AI चालू हो जाएगा
OPENROUTER_API_KEY = ""
# ==========================================

# तेरी कोर स्किल्स (जिनसे Match Score बनेगा)
SKILLS = [
    "ai", "automation", "python", "bot", "scraper", "scraping",
    "tool", "agent", "llm", "workflow", "nocode", "script",
    "api", "remote", "freelance", "mvp", "prototype"
]

def g_rss(query):
    return f"https://google.com{urllib.parse.quote(query)}&hl=en-IN&gl=IN&ceid=IN:en"

# 22+ प्लेटफॉर्म्स के असली और वर्किंग RSS फीड्स
FEEDS = [
    # 1. ग्लोबल रिमोट टेक और AI बोर्ड्स
    ("RemoteOK", "https://remoteok.com"),
    ("WeWorkRemotely Dev", "https://weworkremotely.com"),
    ("Remotive Dev", "https://remotive.com"),
    ("Jobicy Tech", "https://jobicy.com"),
    ("WorkingNomads", "https://workingnomads.com"),
    ("Nodesk Remote", "https://nodesk.co"),
    ("HN Jobs", "https://hnrss.org"),
    ("Python.org Jobs", "https://python.org"),

    # 2. डायरेक्ट फ्रीलांस और गिग बोर्ड्स (Reddit)
    ("Reddit ForHire", "https://reddit.com"),
    ("Reddit Slavelabour", "https://reddit.com"),
    ("Reddit Freelance", "https://reddit.com"),
    ("Reddit Jobs4Bitcoins", "https://reddit.com"),

    # 3. स्टार्टअप्स और इंडियन जॉब पोर्टल्स (via Google News RSS)
    ("Wellfound Startups", g_rss('site:wellfound.com "AI" OR "Automation" OR "Python"')),
    ("YCombinator Jobs", g_rss('site:https://ycombinator.com "AI" OR "Python" OR "Automation"')),
    ("Internshala AI/Py", g_rss('site:internshala.com "AI" OR "Python" OR "Automation"')),
    ("Cutshort India", g_rss('site:cutshort.io "AI" OR "Python" OR "Automation"')),
    ("Instahyre India", g_rss('site:instahyre.com "AI" OR "Python"')),
    ("Naukri Remote", g_rss('site:naukri.com "AI Automation" OR "Python Developer" remote')),

    # 4. फाउंडर्स की डायरेक्ट पोस्ट्स (LinkedIn, X/Twitter, Upwork, Contra)
    ("LinkedIn Founders", g_rss('site:https://linkedin.com "hiring" ("AI automation" OR "AI builder" OR "Python bot")')),
    ("X/Twitter Hiring", g_rss('(site:x.com OR site:twitter.com) "hiring" ("AI automation" OR "AI builder" OR "Python")')),
    ("Upwork AI/Bots", g_rss('site:https://upwork.com ("AI automation" OR "Python bot" OR "scraper")')),
    ("Contra Freelance", g_rss('site:contra.com ("AI" OR "Automation" OR "Python")'))
]

def clean_html(raw_text):
    if not raw_text:
        return ""
    text = html.unescape(raw_text)
    text = re.sub(r'<[^>]+>', ' ', text)
    text = re.sub(r'\s+', ' ', text).strip()
    return text

def extract_contacts(text):
    # 1. WhatsApp / Phone Number निकालना (+91 या इंटरनेशनल/10-डिजिट)
    phone_match = re.search(r'(?:\+91[\-\s]?)?[6-9]\d{9}|\+\d{1,3}[\-\s]?\d{8,12}', text)
    whatsapp = re.sub(r'[^\d]', '', phone_match.group(0)) if phone_match else ""
    if len(whatsapp) == 10:
        whatsapp = "91" + whatsapp

    # 2. X (Twitter) लिंक निकालना
    x_match = re.search(r'https?://(?:www\.)?(?:twitter\.com|x\.com)/[a-zA-Z0-9_]+', text)
    x_url = x_match.group(0) if x_match else ""

    # 3. Email निकालना
    email_match = re.search(r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}', text)
    email = email_match.group(0) if email_match else ""

    return whatsapp, x_url, email

def calculate_score(title, desc):
    combined = (title + " " + desc).lower()
    matched = [s for s in SKILLS if re.search(r'\b' + re.escape(s) + r'\b', combined)]
    if not matched:
        return 0, []
    score = min(98, 45 + len(matched) * 9)
    return score, matched

def generate_pitches(title, source):
    short_dm = (
        f"Hi! Saw your post for '{title}' on {source}. "
        f"I build fast, zero-server AI automation tools, Python bots & working MVPs in 24-48 hrs. "
        f"Happy to share a quick live demo of my recent tools. Can we connect?"
    )
    demo_pitch = (
        f"Hello! Regarding '{title}' — instead of just a resume, I can build a quick working prototype/demo "
        f"for your exact workflow using Python & AI APIs. I've recently built automated video/web tools & scrapers "
        f"that run fast without heavy server costs. Let me know if I can send over my work links!"
    )
    full_proposal = (
        f"Hi Team,\n\nI came across your requirement for '{title}' and it aligns directly with my core work as an "
        f"AI Product Builder & Python Automation Developer.\n\n"
        f"What I bring:\n"
        f"- Rapid prototyping of custom AI workflows, scrapers & browser-based tools\n"
        f"- Zero-server / low-cost architecture for high speed\n"
        f"- Fast turnaround with working demos before scaling\n\n"
        f"Would love to discuss your exact goal and share relevant demos. Best, Abhishek"
    )
    return {"short": short_dm, "demo": demo_pitch, "full": full_proposal}

def fetch_feed(feed_info):
    source_name, url = feed_info
    jobs = []
    atom_ns = "{http://w3.org}"
    try:
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) JobHunterBot/2.0'})
        with urllib.request.urlopen(req, timeout=15) as response:
            xml_data = response.read()
        root = ET.fromstring(xml_data)
        
        items = root.findall('.//item') or root.findall(f'.//{atom_ns}entry')
        
        for item in items[:20]:
            title_el = item.find('title') if item.find('title') is not None else item.find(f'{atom_ns}title')
            link_el = item.find('link') if item.find('link') is not None else item.find(f'{atom_ns}link')
            desc_el = (
                item.find('description') if item.find('description') is not None else
                item.find(f'{atom_ns}content') if item.find(f'{atom_ns}content') is not None else
                item.find(f'{atom_ns}summary')
            )

            title = clean_html(title_el.text if title_el is not None else "")
            link = ""
            if link_el is not None:
                link = link_el.text.strip() if link_el.text else link_el.attrib.get('href', '').strip()
            raw_desc = desc_el.text if desc_el is not None else ""
            desc = clean_html(raw_desc)

            if not title or not link:
                continue

            score, matched_tags = calculate_score(title, desc)
            if score < 50:
                continue

            whatsapp, x_url, email = extract_contacts(raw_desc + " " + desc)
            pitches = generate_pitches(title, source_name)

            jobs.append({
                "id": link,
                "title": title[:115],
                "source": source_name,
                "link": link,
                "score": score,
                "tags": matched_tags[:6],
                "desc": desc[:650] + ("..." if len(desc) > 650 else ""),
                "whatsapp": whatsapp,
                "x_url": x_url,
                "email": email,
                "pitches": pitches,
                "found_at": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
            })
    except Exception as e:
        print(f"Skipping {source_name}: {e}")
    return jobs

def main():
    try:
        with open("jobs_data.json", "r", encoding="utf-8") as f:
            existing_jobs = json.load(f)
    except Exception:
        existing_jobs = []

    seen_ids = {j["id"] for j in existing_jobs}
    seen_titles = {re.sub(r'[^a-z0-9]', '', j["title"].lower()) for j in existing_jobs}
    new_jobs = []

    with ThreadPoolExecutor(max_workers=12) as executor:
        results = executor.map(fetch_feed, FEEDS)
        for feed_jobs in results:
            for job in feed_jobs:
                clean_t = re.sub(r'[^a-z0-9]', '', job["title"].lower())
                if job["id"] not in seen_ids and clean_t not in seen_titles:
                    seen_ids.add(job["id"])
                    seen_titles.add(clean_t)
                    new_jobs.append(job)

    # नई जॉब्स सबसे ऊपर + अधिकतम 150 ताज़ा जॉब्स सेव रहेंगी
    updated_jobs = (new_jobs + existing_jobs)[:150]

    with open("jobs_data.json", "w", encoding="utf-8") as f:
        json.dump(updated_jobs, f, ensure_ascii=False, indent=2)

    print(f"Done! Added {len(new_jobs)} unique jobs. Total stored: {len(updated_jobs)}")

if __name__ == "__main__":
    main()
