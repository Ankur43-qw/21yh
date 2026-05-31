# Market Gap Radar — Gemini Edition
### Reddit Market Intelligence Platform

Market Gap Radar is a production-grade market intelligence system that monitors **250 curated subreddits** via RSS, aggressively filters noise (dropping >90% of posts before LLM analysis), sends high-potential posts to the Google Gemini API in batches of 15 for semantic intelligence, and emails a ranked HTML digest of opportunities and rising themes to `ankurkumarr567@gmail.com`.

---

## 7-Phase Architecture

```
market_gap_radar/
├── main.py              # Scrapes RSS, applies pre-filters, calls batch analysis, clusters themes, dispatches emails
├── pre_filter.py        # 3-Layer Noise pre-filtering
├── gemini_client.py     # Batching controller calling gemini-1.5-flash
├── scorer.py            # SaaS-weighted opportunity scoring engine
├── clustering.py        # Local keyword-based theme aggregator
├── emailer.py           # Compiles HTML digest and sends SMTP email
├── database.py          # SQLite connections, deduplication, clusters mapping
├── config.py            # 250 subreddits registry, scoring categories, and keyword dictionaries
├── .env                 # API keys & SMTP configurations
├── requirements.txt     # Dependency definitions
└── railway.json         # Railway deployment configurations
```

### Phase 1: 250 Subreddit Registry
Maintains a SQLite table `subreddits` populated automatically at startup with 250 subreddits classified across 5 tiers (Priority 1 to 3).

### Phase 2: Aggressive 3-Layer Pre-Filter
Drops 90%+ of posts before sending to the LLM to keep cost near zero:
1.  **Layer 1 (RSS Noise Filter)**: Skips bot posts, short titles (<20 chars), all-caps, and noise phrases (*"meme"*, *"vote"*, *"weekly thread"*, etc).
2.  **Layer 2 (Keyword Gate)**: Forces posts to contain at least 1 keyword matching business, marketing, growth, launch, startup, or SaaS terms.
3.  **Layer 3 (SaaS Priority Flagger)**: Flags posts containing 2+ SaaS keywords for priority processing.

### Phase 3: Gemini Batch Analysis
Groups candidates into batches of 15 and sends a single API call per batch to `gemini-1.5-flash` with `response_mime_type="application/json"` to generate structured intelligence (Urgency, Intent, Relevance, Solutions, Opportunity Note, Outreach Angle).

### Phase 4: SaaS-Weighted Scoring
Formulates opportunity scores (0-100) using weights:
*   `solution_fit` * 10
*   `x1.5` for SaaS Priority
*   `x1.3` for Buying Intent
*   `x1.2` for Urgency
*   `x1.1` or `x0.8` or `x0.6` based on categories (customer acquisition, tool discovery, general discussion).

### Phase 5: Local Keyword Clustering
Thematic clustering groups similar posts by extracting top 3 keywords and checking overlaps with existing themes. Triggers rising alerts when count hits 5+ or average score crosses 75.

### Phase 6: Email Digest
Delivers reports showing Top Opportunities, "🚀 SaaS Priority" tags, "HOT LEAD" warnings, and lists of "Rising Themes".

---

## Setup & Running

### Local Environment
1.  Install dependencies:
    ```bash
    pip install -r requirements.txt
    ```
2.  Configure `.env` with your Google AI Studio Gemini API key:
    ```ini
    GEMINI_API_KEY=your_gemini_api_key_here
    EMAIL_SENDER=your_gmail@gmail.com
    EMAIL_PASSWORD=your_16_char_app_password_here
    EMAIL_RECIPIENT=ankurkumarr567@gmail.com
    ```
3.  Start the scheduler:
    ```bash
    python main.py
    ```

---

## Deployment (Railway)

1.  Create a new project on [Railway.app](https://railway.app/).
2.  Connect your GitHub repository.
3.  Set up the Environment Variables matching `.env` in the Railway dashboard.
4.  Railway will automatically detect `railway.json` and deploy the service using Nixpacks to run `python main.py` continuously.
