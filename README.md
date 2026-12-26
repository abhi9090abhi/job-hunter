# ⚡ 24x7 AI Job Hunter Command Center

A zero-server, fully automated job aggregation and application command center built for **AI, Automation, Python, and Fresher roles** across India and Remote.

Runs 24/7 on **GitHub Actions** (₹0 cost), filters jobs using a multi-factor scoring engine, and serves a clean, mobile-friendly interactive UI via **GitHub Pages**.

---

## 🚀 Features

- **Automated 24x7 Pipeline:** GitHub Actions runs every 2 hours to fetch fresh jobs, deduplicate, filter, and commit updated data.
- **Multi-Source Legal Aggregation:** Pulls from public RSS feeds, free job APIs (Arbeitnow, Remotive, RemoteOK, HN Jobs, Python.org, Reddit), and India-specific Google News RSS queries (Wellfound, Internshala, Cutshort, Naukri, Foundit, LinkedIn Jobs).
- **Smart Filtering:**
  - Positive title matching for `AI`, `Automation`, `Python`, `Bot`, `Agent`, `LLM`, `Intern`, `Fresher`, `Junior`, `Associate`.
  - Excludes senior/irrelevant roles (`Director`, `Head`, `3+ years`, `5+ years`, `Sales`, `Crypto`, `LinkedIn profiles`, news articles).
- **Multi-Factor Match Scoring (up to 98%):**
  - Core AI/automation title relevance (+25)
  - Python/Bot/LLM keywords (+20)
  - Fresher/Intern/Junior boost (+15)
  - Entry-level description signals (+10)
  - Remote / Work From Home (+5)
  - India city boost (+15 for Bangalore, Gurugram, Delhi, Noida, Hyderabad, Indore, Pune, Mumbai, Chennai, Ahmedabad, Kolkata, Jaipur, Pan India)
- **Interactive Command Center UI:**
  - Collapsible job cards with match percentage badge
  - Sort by Match % or Newest
  - Filter by 80%+ match, Not Applied, or Direct Contact
  - Search across titles and descriptions
  - Google News headline notice + direct "Apply / Full Details" button
  - Pitch templates (Short DM / Demo Pitch / Full Proposal) with editable text
  - One-click **Copy + Links** (auto-attaches your GitHub, LinkedIn, Portfolio, Resume, Email, Phone)
  - **AI Prompt** copy button for ChatGPT/Gemini personalization
  - **Mark Done** tracker saved in browser `localStorage`
  - Profile modal to save your links locally (no login required)

---

## 🛠️ Tech Stack

| Layer | Technology |
|---|---|
| **Data Pipeline** | Python 3 (standard library only — zero pip dependencies) |
| **Automation** | GitHub Actions (cron every 2 hours + manual dispatch) |
| **Storage** | `jobs_data.json` + `seen_ids.json` (committed back to repo) |
| **Frontend** | Vanilla HTML5, CSS3, JavaScript (no frameworks) |
| **Hosting** | GitHub Pages (static, ₹0 cost) |

---

## 📁 Repository Structure

```text
job-hunter/
├── .github/
│   └── workflows/
│       └── job-hunter.yml      # GitHub Actions cron workflow
├── hunter.py                   # Zero-dependency job fetcher, filter & scorer
├── index.html                  # Job Hunter Command Center UI
├── jobs_data.json              # Auto-updated job database (max 200 jobs)
├── seen_ids.json               # Persistent deduplication store
└── README.md
