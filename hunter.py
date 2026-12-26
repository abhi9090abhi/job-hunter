import urllib.request
import urllib.parse
import xml.etree.ElementTree as ET
import json
import re
import html
import time
from datetime import datetime, timezone
from concurrent.futures import ThreadPoolExecutor

# ==========================================
# OPTIONAL: OpenRouter API Key (AI pitch ke liye)
OPENROUTER_API_KEY = ""
# ==========================================

SKILLS = [
    "ai agent", "agentic", "llm", "rag", "langchain", "crewai",
    "openai", "gemini", "claude", "prompt engineering",
    "automation engineer", "workflow automation", "n8n", "zapier",
    "python automation", "bot developer", "scraper", "rpa",
    "ai builder", "ai developer", "automation developer", "python developer",
    "ai automation", "python bot", "api integration", "web scraping",
    "fastapi", "flask", "docker", "sql", "postgresql"
]

POSITIVE_TITLE_WORDS = [
    "automation", "python", "ai engineer", "ai developer", "ai builder",
    "agent", "llm", "bot", "scraper", "rpa", "workflow", "intern",
    "fresher", "junior", "associate", "ai specialist", "ai intern",
    "genai", "ml engineer", "trainee", "entry level"
]

NEGATIVE_TITLE_WORDS = [
    "director", "head of", "vp", "vice president", "chief",
    "senior react", "senior full", "full stack", "fullstack",
    "management", "tax", "analyst", "relationship", "sales",
    "marketing", "specialist |", " - linkedin", "profile", "vows to",
    "crypto", "institutional", "falcon", "detection engineer",
    "intelligence analyst", "korean", "nurse", "doctor", "cashier",
    "senior staff", "staff engineer", "principal", "architect",
    "senior software", "senior data", "senior ml"
]

NEGATIVE_DESC_WORDS = [
    "5+ years", "6+ years", "7+ years", "8+ years", "10+ years",
    "3+ years", "4+ years",
    "years of experience", "senior director"
]

INDIA_CITIES = [
    "bangalore", "bengaluru", "gurugram", "gurgaon", "delhi",
    "noida", "hyderabad", "indore", "pune", "mumbai",
    "chennai", "ahmedabad", "kolkata", "jaipur", "pan india",
    "india", "remote india"
]

def g_rss(query):
    return f"https://news.google.com/rss/search?q={urllib.parse.quote(query)}&hl=en-IN&gl=IN&ceid=IN:en"

FEEDS = [
    # Remote + Global Tech Boards
    ("RemoteOK", "https://remoteok.com/remote-jobs.rss"),
    ("Remotive API", "https://remotive.com/api/remote-jobs?category=software-dev"),
    ("HN Jobs", "https://hnrss.org/jobs"),
    ("Python.org Jobs", "https://www.python.org/jobs/feed/rss/"),
    ("Reddit ForHire", "https://www.reddit.com/r/forhire/.rss"),

    # India-specific Google News queries (city + role targeted)
    ("Wellfound India AI", g_rss('site:wellfound.com ("AI Engineer" OR "AI Builder" OR "Automation") India')),
    ("Wellfound Bangalore", g_rss('site:wellfound.com ("AI" OR "Python" OR "Automation") (Bangalore OR Bengaluru)')),
    ("Wellfound Gurgaon", g_rss('site:wellfound.com ("AI" OR "Python" OR "Automation") (Gurgaon OR Gurugram OR Delhi OR Noida)')),
    ("Wellfound Hyderabad", g_rss('site:wellfound.com ("AI" OR "Python" OR "Automation") Hyderabad')),
    ("Wellfound Pune", g_rss('site:wellfound.com ("AI" OR "Python" OR "Automation") Pune')),
    ("Wellfound Mumbai", g_rss('site:wellfound.com ("AI" OR "Python" OR "Automation") Mumbai')),
    ("Wellfound Indore", g_rss('site:wellfound.com ("AI" OR "Python" OR "Automation") Indore')),

    # Fresher-specific
    ("Internshala AI", g_rss('site:internshala.com ("AI" OR "Automation" OR "Python") Work From Home')),
    ("Internshala Fresher", g_rss('site:internshala.com ("AI" OR "Python" OR "Automation") "fresher" OR "intern"')),
    ("Fresherworld AI", g_rss('site:fresherworld.com ("AI" OR "Python" OR "Automation")')),
    ("Wellfound Intern", g_rss('site:wellfound.com ("AI intern" OR "Python intern" OR "Automation intern") India')),
    ("Cutshort Fresher", g_rss('site:cutshort.io ("AI" OR "Python") "fresher" OR "0-1 years"')),
    ("Naukri Fresher", g_rss('site:naukri.com ("AI" OR "Python" OR "Automation") "fresher" OR "0-2 years"')),

    # General India job boards
    ("Cutshort India", g_rss('site:cutshort.io ("AI" OR "Python" OR "Automation") (Bangalore OR Gurgaon OR Hyderabad OR Remote)')),
    ("Naukri India", g_rss('site:naukri.com ("AI Engineer" OR "Python Developer" OR "Automation") (Bangalore OR Gurgaon OR Delhi OR Noida OR Hyderabad OR Indore OR Pune)')),
    ("Foundit India", g_rss('site:foundit.in ("AI" OR "Python" OR "Automation") India')),
    ("LinkedIn Jobs India", g_rss('site:linkedin.com/jobs ("AI Engineer" OR "Python Developer" OR "Automation") India')),
    ("YCombinator Jobs", g_rss('site:news.ycombinator.com/jobs ("AI" OR "Python")')),
]

ATOM_NS = "{http://www.w3.org/2005/Atom}"

def clean_html(raw_text):
    if not raw_text:
        return ""
    text = html.unescape(raw_text)
    text = re.sub(r'<[^>]+>', ' ', text)
    text = re.sub(r'\s+', ' ', text).strip()
    return text

def is_title_relevant(title):
    t = title.lower()
    if any(neg in t for neg in NEGATIVE_TITLE_WORDS):
        return False
    return any(pos in t for pos in POSITIVE_TITLE_WORDS)

def is_desc_relevant(desc):
    d = desc.lower()
    return not any(neg in d for neg in NEGATIVE_DESC_WORDS)

def is_linkedin_profile(title, desc):
    t = title.lower()
    d = desc.lower()
    if "linkedin" in d and "|" in t:
        return True
    return False

def city_boost(title, desc):
    combined = (title + " " + desc).lower()
    if any(city in combined for city in INDIA_CITIES):
        return 15
    return 0

def calculate_score(title, desc):
    t = title.lower()
    d = desc.lower()
    score = 45
    if "ai" in t or "automation" in t:
        score += 25
    if "python" in t or "bot" in t or "agent" in t or "llm" in t:
        score += 20

    # Fresher boost
    if any(w in t for w in ["intern", "fresher", "junior", "associate", "trainee", "entry level"]):
        score += 15
    if any(w in d for w in ["0-1 year", "0-2 year", "fresher", "no experience", "entry level"]):
        score += 10

    if "remote" in d or "work from home" in d:
        score += 5
    score += city_boost(title, desc)
    return min(98, score), [s for s in SKILLS if s in t or s in d][:8]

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
            with urllib.request.urlopen(req, timeout=20) as response:
                raw_data = response.read()
                content_type = response.headers.get('Content-Type', '')

            is_json = 'json' in content_type.lower() or raw_data.strip().startswith(b'{') or raw_data.strip().startswith(b'[')

            if is_json:
                data = json.loads(raw_data.decode('utf-8'))
                items = data.get('data', data.get('jobs', [])) if isinstance(data, dict) else data
                for item in items[:30]:
                    title = clean_html(item.get('title', '') or item.get('job_title', ''))
                    link = item.get('url', '') or item.get('link', '') or item.get('job_url', '')
                    desc = clean_html(item.get('description', '') or item.get('job_description', ''))
                    if not title or not link:
                        continue
                    if not is_title_relevant(title):
                        continue
                    if not is_desc_relevant(desc):
                        continue
                    if is_linkedin_profile(title, desc):
                        continue
                    score, tags = calculate_score(title, desc)
                    if score < 60:
                        continue
                    jobs.append({
                        "id": link,
                        "title": title[:150],
                        "source": source_name,
                        "link": link,
                        "score": score,
                        "tags": tags,
                        "detected_skills": tags,
                        "desc": desc[:2000] + ("..." if len(desc) > 2000 else ""),
                        "whatsapp": "",
                        "x_url": "",
                        "email": "",
                        "pitches": generate_pitches(title, source_name),
                        "found_at": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
                    })
                return jobs

            else:
                root = ET.fromstring(raw_data)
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
                    desc = clean_html(desc_el.text if desc_el is not None else "")

                    if not title or not link:
                        continue
                    if not is_title_relevant(title):
                        continue
                    if not is_desc_relevant(desc):
                        continue
                    if is_linkedin_profile(title, desc):
                        continue

                    score, tags = calculate_score(title, desc)
                    if score < 60:
                        continue

                    jobs.append({
                        "id": link,
                        "title": title[:150],
                        "source": source_name,
                        "link": link,
                        "score": score,
                        "tags": tags,
                        "detected_skills": tags,
                        "desc": desc[:2000] + ("..." if len(desc) > 2000 else ""),
                        "whatsapp": "",
                        "x_url": "",
                        "email": "",
                        "pitches": generate_pitches(title, source_name),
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

    # Purani irrelevant jobs ko bhi filter karo
    existing_jobs = [
        j for j in existing_jobs
        if is_title_relevant(j.get("title", ""))
        and is_desc_relevant(j.get("desc", ""))
        and not is_linkedin_profile(j.get("title", ""), j.get("desc", ""))
    ]

    try:
        with open("seen_ids.json", "r", encoding="utf-8") as f:
            seen_ids = set(json.load(f))
    except Exception:
        seen_ids = set()

    seen_titles = {re.sub(r'[^a-z0-9]', '', j["title"].lower()) for j in existing_jobs}
    new_jobs = []

    with ThreadPoolExecutor(max_workers=10) as executor:
        results = executor.map(fetch_feed, FEEDS)
        for feed_jobs in results:
            for job in feed_jobs:
                clean_t = re.sub(r'[^a-z0-9]', '', job["title"].lower())
                if job["id"] not in seen_ids and clean_t not in seen_titles:
                    seen_ids.add(job["id"])
                    seen_titles.add(clean_t)
                    new_jobs.append(job)

    updated_jobs = (new_jobs + existing_jobs)[:200]

    with open("jobs_data.json", "w", encoding="utf-8") as f:
        json.dump(updated_jobs, f, ensure_ascii=False, indent=2)

    with open("seen_ids.json", "w", encoding="utf-8") as f:
        json.dump(list(seen_ids)[-1500:], f)

    print(f"Done! Added {len(new_jobs)} unique jobs. Total stored: {len(updated_jobs)}")

if __name__ == "__main__":
    main()
