import urllib.request
import urllib.parse
import xml.etree.ElementTree as ET
import json
import re
import html
import time
from datetime import datetime, timezone
from concurrent.futures import ThreadPoolExecutor

OPENROUTER_API_KEY = ""

SKILLS = [
    "ai", "automation", "python", "bot", "scraper", "scraping",
    "tool", "agent", "llm", "workflow", "nocode", "script",
    "api", "remote", "freelance", "mvp", "prototype"
]

def g_rss(query):
    return f"https://news.google.com/rss/search?q={urllib.parse.quote(query)}&hl=en-IN&gl=IN&ceid=IN:en"

FEEDS = [
    ("RemoteOK", "https://remoteok.com/remote-jobs.rss"),
    ("WeWorkRemotely Dev", "https://weworkremotely.com/categories/remote-programming-jobs.rss"),
    ("Remotive Dev", "https://remotive.com/remote-jobs/software-dev/feed"),
    ("Jobicy Tech", "https://jobicy.com/?feed=job_feed&job_categories=tech"),
    ("WorkingNomads", "https://www.workingnomads.com/jobs?category=development&format=rss"),
    ("Nodesk Remote", "https://nodesk.co/remote-jobs/index.xml"),
    ("HN Jobs", "https://hnrss.org/jobs"),
    ("Python.org Jobs", "https://www.python.org/jobs/feed/rss/"),
    ("Reddit ForHire", "https://www.reddit.com/r/forhire/.rss"),
    ("Reddit Slavelabour", "https://www.reddit.com/r/slavelabour/.rss"),
    ("Reddit Freelance", "https://www.reddit.com/r/freelance/.rss"),
    ("Reddit Jobs4Bitcoins", "https://www.reddit.com/r/Jobs4Bitcoins/.rss"),
    ("Wellfound Startups", g_rss('site:wellfound.com "AI" OR "Automation" OR "Python"')),
    ("YCombinator Jobs", g_rss('site:ycombinator.com "AI" OR "Python" OR "Automation"')),
    ("Internshala AI/Py", g_rss('site:internshala.com "AI" OR "Python" OR "Automation"')),
    ("Cutshort India", g_rss('site:cutshort.io "AI" OR "Python" OR "Automation"')),
    ("Instahyre India", g_rss('site:instahyre.com "AI" OR "Python"')),
    ("Naukri Remote", g_rss('site:naukri.com "AI Automation" OR "Python Developer" remote')),
    ("LinkedIn Founders", g_rss('site:linkedin.com "hiring" ("AI automation" OR "AI builder" OR "Python bot")')),
    ("X/Twitter Hiring", g_rss('(site:x.com OR site:twitter.com) "hiring" ("AI automation" OR "AI builder" OR "Python")')),
    ("Upwork AI/Bots", g_rss('site:upwork.com ("AI automation" OR "Python bot" OR "scraper")')),
    ("Contra Freelance", g_rss('site:contra.com ("AI" OR "Automation" OR "Python")'))
]

ATOM_NS = "{http://www.w3.org/2005/Atom}"

def clean_html(raw_text):
    if not raw_text:
        return ""
    text = html.unescape(raw_text)
    text = re.sub(r'<[^>]+>', ' ', text)
    text = re.sub(r'\s+', ' ', text).strip()
    return text

def extract_contacts(text):
    phone_match = re.search(r'(?:\+91[\-\s]?)?[6-9]\d{9}|\+\d{1,3}[\-\s]?\d{8,12}', text)
    whatsapp = re.sub(r'[^\d]', '', phone_match.group(0)) if phone_match else ""
    if len(whatsapp) == 10:
        whatsapp = "91" + whatsapp
    x_match = re.search(r'https?://(?:www\.)?(?:twitter\.com|x\.com)/[a-zA-Z0-9_]+', text)
    x_url = x_match.group(0) if x_match else ""
    email_match = re.search(r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}', text)
    email = email_match.group(0) if email_match else ""
    return whatsapp, x_url, email

def calculate_score(title, desc):
    combined = (title + " " + desc).lower()
    matched = [s for s in SKILLS if re.search(r'\b' + re.escape(s) + r'\b', combined, re.IGNORECASE)]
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
    for attempt in range(2):
        try:
            req = urllib.request.Request(
                url,
                headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) JobHunterBot/2.0'}
            )
            with urllib.request.urlopen(req, timeout=15) as response:
                xml_data = response.read()
            root = ET.fromstring(xml_data)

            items = root.findall('.//item') or root.findall(f'.//{ATOM_NS}entry')

            for item in items[:20]:
                title_el = item.find('title') if item.find('title') is not None else item.find(f'{ATOM_NS}title')
                link_el = item.find('link') if item.find('link') is not None else item.find(f'{ATOM_NS}link')
                desc_el = (
                    item.find('description') if item.find('description') is not None else
                    item.find(f'{ATOM_NS}content') if item.find(f'{ATOM_NS}content') is not None else
                    item.find(f'{ATOM_NS}summary')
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
            return jobs
        except Exception as e:
            if attempt == 1:
                print(f"Skipping {source_name}: {e}")
            else:
                time.sleep(1)
    return jobs

def main():
    try:
        with open("jobs_data.json", "r", encoding="utf-8") as f:
            existing_jobs = json.load(f)
    except Exception:
        existing_jobs = []

    try:
        with open("seen_ids.json", "r", encoding="utf-8") as f:
            seen_ids = set(json.load(f))
    except Exception:
        seen_ids = set()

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

    updated_jobs = (new_jobs + existing_jobs)[:150]

    with open("jobs_data.json", "w", encoding="utf-8") as f:
        json.dump(updated_jobs, f, ensure_ascii=False, indent=2)

    with open("seen_ids.json", "w", encoding="utf-8") as f:
        json.dump(list(seen_ids)[-1000:], f)

    print(f"Done! Added {len(new_jobs)} unique jobs. Total stored: {len(updated_jobs)}")

if __name__ == "__main__":
    main()
