from flask import Flask, render_template, request, jsonify
import sqlite3
import os
import json
import urllib.request
import urllib.parse
import urllib.error
from datetime import datetime, timedelta

app = Flask(__name__)
DB_PATH = "dashboard.db"

# Load content playbook once at startup
PLAYBOOK_PATH = os.path.join(os.path.dirname(__file__), "content_playbook.md")
def load_playbook():
    try:
        with open(PLAYBOOK_PATH, "r") as f:
            return f.read()
    except FileNotFoundError:
        return ""

CONTENT_PLAYBOOK = load_playbook()

# Search topics that the content agent monitors
WATCH_TOPICS = [
    "mParticle",
    "customer data platform CDP",
    "Rokt acquisition",
    "Hightouch CDP",
    "Braze marketing",
    "agentic AI marketing",
    "marketing data activation",
    "ROAS performance marketing",
]


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    conn = get_db()
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS initiatives (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            phase TEXT NOT NULL,
            name TEXT NOT NULL,
            description TEXT,
            dri TEXT,
            sort_order INTEGER DEFAULT 0
        );

        CREATE TABLE IF NOT EXISTS tactics (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            initiative_id INTEGER NOT NULL,
            name TEXT NOT NULL,
            description TEXT,
            status TEXT DEFAULT 'not_started',
            effort TEXT DEFAULT 'medium',
            impact TEXT DEFAULT 'medium',
            due_date TEXT,
            notes TEXT,
            created_at TEXT DEFAULT (datetime('now')),
            updated_at TEXT DEFAULT (datetime('now')),
            FOREIGN KEY (initiative_id) REFERENCES initiatives(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS articles (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            url TEXT,
            source TEXT,
            published_at TEXT,
            summary TEXT,
            relevance_reason TEXT,
            suggested_content_type TEXT,
            suggested_angle TEXT,
            status TEXT DEFAULT 'new',
            fetched_at TEXT DEFAULT (datetime('now'))
        );

        CREATE TABLE IF NOT EXISTS drafts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            article_id INTEGER,
            title TEXT NOT NULL,
            content_type TEXT,
            body TEXT,
            status TEXT DEFAULT 'draft',
            initiative_id INTEGER,
            created_at TEXT DEFAULT (datetime('now')),
            updated_at TEXT DEFAULT (datetime('now')),
            FOREIGN KEY (article_id) REFERENCES articles(id),
            FOREIGN KEY (initiative_id) REFERENCES initiatives(id)
        );
    """)

    # Seed initiatives if empty
    count = conn.execute("SELECT COUNT(*) FROM initiatives").fetchone()[0]
    if count == 0:
        seed_initiatives(conn)

    conn.commit()
    conn.close()


def seed_initiatives(conn):
    initiatives = [
        ("Immediate", "Messaging Pivot", "Drop CDP narrative externally. Lead with 'Performance Made Easy' and 'Performance Supercharged by Agentic.' Update QBR decks, sales one-pagers, LinkedIn, email templates.", "Aniyah Smith", 1),
        ("Immediate", "Client NPS Survey Relaunch", "Relaunch the large half-yearly NPS/sentiment survey. Blocker for feedback-loop reactivation.", "Ava Ginsberg", 2),
        ("Immediate", "Biweekly Outreach Motion", "Stand up more frequent product update cadence. Pair with Early Adoption program so clients on early access have a clear outreach rhythm.", "Ava Ginsberg", 3),
        ("Short-term (2-4 weeks)", "Incentive Campaign for Case Studies", "Launch internal campaign targeting CSMs. $1,000 stipend per branded case study. Budget: $20k-$30k total. Brief out, define offer, create assets for GTM all-hands.", "Aniyah Smith", 4),
        ("Short-term (2-4 weeks)", "Performance Proof Points", "Secure 1-2 client testimonials with concrete ROAS numbers (Spotify as possibility). Define incentive structure (early feature access, credits) and brief CSM team.", "Liz Hecht", 5),
        ("Short-term (2-4 weeks)", "GTM All-Hands Speaking Slot", "Reinforce Rokt/mParticle win-win partnership narrative. Internal audience needs to understand mParticle adoption creates stickier, higher-value Rokt ad spenders.", "Aniyah Smith", 6),
        ("Short-term (2-4 weeks)", "Product Demo Refresh", "Activate external visual assets for new product vision including YouTube-format demo video. Coordinate with product on agentic demo timeline (CAB in fall is hard deadline).", "Rob Mostransky", 7),
        ("Short-term (2-4 weeks)", "Competitive Media Review", "Audit all external materials comparing mParticle against Hightouch. Flag anything that undercuts the new performance narrative or uses outdated CDP framing.", "Aniyah Smith", 8),
        ("Mid-term (Q2-Q3)", "Braze Partnership Motion", "Joint marketing investment, co-branded case studies, and feature integration. Coordinate with Braze relationship owner.", "Aniyah Smith, Molly Wagman", 9),
        ("Mid-term (Q2-Q3)", "Snowflake + Databricks Strategy", "Logo together on a case study or co-funded incentive. Research their charitable/community arms as entry point for relationship building.", "Aniyah Smith, Molly Wagman", 10),
        ("Mid-term (Q2-Q3)", "RFP Guide", "Develop 'shingle approach' CDP strengths document. Competitive defense asset and sales enablement piece. Obtain Hightouch response doc for competitive analysis.", "Ava Ginsberg", 11),
        ("Mid-term (Q2-Q3)", "Hiring Announcements as Marketing", "Post open roles on LinkedIn and draft client-facing email framing hiring as signal of investment and stability post-acquisition. FUD counter.", "Jillian Burnett", 12),
        ("Mid-term (Q2-Q3)", "Thought Leadership Content", "Senior-level external content on acquisition journey, technology uplift, and what the team has built. Counter 'company in flux' narrative with evidence of momentum.", "Aniyah Smith", 13),
    ]
    conn.executemany(
        "INSERT INTO initiatives (phase, name, description, dri, sort_order) VALUES (?, ?, ?, ?, ?)",
        initiatives
    )


# ===========================
# News / Article Fetching
# ===========================

def fetch_news_articles(query, num_results=5):
    """Fetch articles from NewsAPI. Falls back to GNews if no key."""
    newsapi_key = os.environ.get("NEWSAPI_KEY", "")
    if newsapi_key:
        return _fetch_newsapi(query, newsapi_key, num_results)

    gnews_key = os.environ.get("GNEWS_KEY", "")
    if gnews_key:
        return _fetch_gnews(query, gnews_key, num_results)

    # Fallback: use free GNews without key (limited)
    return _fetch_gnews_free(query, num_results)


def _fetch_newsapi(query, api_key, num_results):
    from_date = (datetime.now() - timedelta(days=14)).strftime("%Y-%m-%d")
    params = urllib.parse.urlencode({
        "q": query,
        "from": from_date,
        "sortBy": "relevancy",
        "pageSize": num_results,
        "language": "en",
        "apiKey": api_key
    })
    url = f"https://newsapi.org/v2/everything?{params}"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "mParticleDashboard/1.0"})
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read().decode())
            return [{
                "title": a.get("title", ""),
                "url": a.get("url", ""),
                "source": a.get("source", {}).get("name", ""),
                "published_at": a.get("publishedAt", ""),
                "summary": a.get("description", ""),
            } for a in data.get("articles", [])[:num_results]]
    except Exception as e:
        print(f"NewsAPI error: {e}")
        return []


def _fetch_gnews(query, api_key, num_results):
    params = urllib.parse.urlencode({
        "q": query,
        "lang": "en",
        "max": num_results,
        "token": api_key
    })
    url = f"https://gnews.io/api/v4/search?{params}"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "mParticleDashboard/1.0"})
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read().decode())
            return [{
                "title": a.get("title", ""),
                "url": a.get("url", ""),
                "source": a.get("source", {}).get("name", ""),
                "published_at": a.get("publishedAt", ""),
                "summary": a.get("description", ""),
            } for a in data.get("articles", [])[:num_results]]
    except Exception as e:
        print(f"GNews error: {e}")
        return []


def _fetch_gnews_free(query, num_results):
    """Minimal free fallback using Google News RSS."""
    encoded = urllib.parse.quote(query)
    url = f"https://news.google.com/rss/search?q={encoded}&hl=en-US&gl=US&ceid=US:en"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "mParticleDashboard/1.0"})
        with urllib.request.urlopen(req, timeout=10) as resp:
            content = resp.read().decode()
            # Simple XML parsing without external deps
            articles = []
            items = content.split("<item>")[1:]
            for item in items[:num_results]:
                title = _extract_xml_tag(item, "title")
                link = _extract_xml_tag(item, "link")
                pub_date = _extract_xml_tag(item, "pubDate")
                source = _extract_xml_tag(item, "source")
                articles.append({
                    "title": title,
                    "url": link,
                    "source": source,
                    "published_at": pub_date,
                    "summary": "",
                })
            return articles
    except Exception as e:
        print(f"Google News RSS error: {e}")
        return []


def _extract_xml_tag(text, tag):
    start = text.find(f"<{tag}")
    if start == -1:
        return ""
    start = text.find(">", start) + 1
    end = text.find(f"</{tag}>", start)
    if end == -1:
        return ""
    value = text[start:end].strip()
    # Strip CDATA
    if value.startswith("<![CDATA["):
        value = value[9:]
    if value.endswith("]]>"):
        value = value[:-3]
    return value


# ===========================
# Claude API for Content Drafting
# ===========================

def call_llm(system_prompt, user_prompt):
    """Call OpenAI API for content generation."""
    api_key = os.environ.get("OPENAI_API_KEY", "")
    if not api_key:
        return None, "OPENAI_API_KEY not set. Add it in Replit Secrets."

    url = "https://api.openai.com/v1/chat/completions"
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {api_key}",
    }
    payload = json.dumps({
        "model": "gpt-4o",
        "max_tokens": 2000,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ]
    }).encode()

    try:
        req = urllib.request.Request(url, data=payload, headers=headers, method="POST")
        with urllib.request.urlopen(req, timeout=60) as resp:
            data = json.loads(resp.read().decode())
            text = data.get("choices", [{}])[0].get("message", {}).get("content", "")
            return text, None
    except urllib.error.HTTPError as e:
        body = e.read().decode()
        return None, f"OpenAI API error ({e.code}): {body}"
    except Exception as e:
        return None, f"OpenAI API error: {str(e)}"


def analyze_article_relevance(article):
    """Use Claude to analyze why an article is relevant and suggest content."""
    system = f"""You are a marketing content strategist for mParticle (owned by Rokt).
Use this playbook to guide your analysis:

{CONTENT_PLAYBOOK}

Respond in JSON with these fields:
- relevance_reason: 1-2 sentences on why this article matters for mParticle marketing
- suggested_content_type: one of "linkedin_post", "blog_post", "thought_leadership", "client_email", "internal_brief", "competitive_response"
- suggested_angle: 2-3 sentences on the content angle mParticle should take, referencing the playbook messaging"""

    user = f"""Analyze this article for mParticle content opportunities:

Title: {article['title']}
Source: {article['source']}
Summary: {article['summary']}
URL: {article['url']}"""

    text, err = call_llm(system, user)
    if err:
        return {
            "relevance_reason": "Could not analyze — " + err,
            "suggested_content_type": "blog_post",
            "suggested_angle": ""
        }
    try:
        # Try to parse JSON from response
        # Handle case where Claude wraps in markdown code block
        cleaned = text.strip()
        if cleaned.startswith("```"):
            cleaned = cleaned.split("\n", 1)[1]
            cleaned = cleaned.rsplit("```", 1)[0]
        return json.loads(cleaned)
    except json.JSONDecodeError:
        return {
            "relevance_reason": text[:300],
            "suggested_content_type": "blog_post",
            "suggested_angle": ""
        }


def draft_content(article, content_type, custom_angle=""):
    """Use Claude to draft content based on an article and the playbook."""
    type_instructions = {
        "linkedin_post": "Write a LinkedIn post (150-250 words). Professional but engaging. Include a hook, insight, and CTA. No hashtag spam — 2-3 max.",
        "blog_post": "Write a blog post (500-800 words). Include a compelling headline, intro hook, 2-3 key sections, and a conclusion that ties back to mParticle's value.",
        "thought_leadership": "Write a thought leadership article (600-1000 words) suitable for a senior exec byline (Jillian Burnett). Authoritative, forward-looking, evidence-based.",
        "client_email": "Write a client-facing email (150-250 words). Warm, direct, results-focused. Clear subject line and CTA.",
        "internal_brief": "Write an internal GChat/Slack summary (100-200 words). Concise, action-oriented. Flag what the team should know and any recommended response.",
        "competitive_response": "Write a competitive response brief (300-500 words). Analyze the competitive angle, recommend our counter-narrative, and provide talking points for the GTM team.",
    }

    instructions = type_instructions.get(content_type, type_instructions["blog_post"])

    system = f"""You are a senior marketing content writer for mParticle (owned by Rokt).
You MUST follow this content playbook strictly:

{CONTENT_PLAYBOOK}

Key rules:
- NEVER use "CDP" as mParticle's primary descriptor
- Lead with "Performance Made Easy" messaging
- Back claims with specifics, not fluff
- Match the tone guidelines for the content type"""

    angle_text = f"\nSpecific angle requested: {custom_angle}" if custom_angle else ""

    user = f"""Draft content based on this article:

Title: {article['title']}
Source: {article['source']}
Summary: {article['summary']}
URL: {article['url']}

Content type: {content_type}
{instructions}
{angle_text}

Write the content now. Start with the headline/subject line."""

    text, err = call_llm(system, user)
    if err:
        return None, err
    return text, None


# ===========================
# Routes — Dashboard
# ===========================

@app.route("/")
def index():
    return render_template("index.html")


@app.route("/content")
def content_agent():
    return render_template("content.html")


@app.route("/api/dashboard")
def dashboard_data():
    conn = get_db()
    initiatives = conn.execute(
        "SELECT * FROM initiatives ORDER BY sort_order"
    ).fetchall()
    tactics = conn.execute(
        "SELECT * FROM tactics ORDER BY created_at DESC"
    ).fetchall()
    conn.close()

    initiatives_list = [dict(row) for row in initiatives]
    tactics_list = [dict(row) for row in tactics]

    tactics_by_init = {}
    for t in tactics_list:
        tactics_by_init.setdefault(t["initiative_id"], []).append(t)

    phases = {}
    for init in initiatives_list:
        phase = init["phase"]
        if phase not in phases:
            phases[phase] = {"name": phase, "initiatives": [], "total_tactics": 0, "completed_tactics": 0}
        init_tactics = tactics_by_init.get(init["id"], [])
        completed = sum(1 for t in init_tactics if t["status"] == "completed")
        init["tactics"] = init_tactics
        init["tactic_count"] = len(init_tactics)
        init["completed_count"] = completed
        init["progress"] = round((completed / len(init_tactics) * 100) if init_tactics else 0)
        phases[phase]["initiatives"].append(init)
        phases[phase]["total_tactics"] += len(init_tactics)
        phases[phase]["completed_tactics"] += completed

    for p in phases.values():
        p["progress"] = round((p["completed_tactics"] / p["total_tactics"] * 100) if p["total_tactics"] else 0)

    total = len(tactics_list)
    completed = sum(1 for t in tactics_list if t["status"] == "completed")
    in_progress = sum(1 for t in tactics_list if t["status"] == "in_progress")
    blocked = sum(1 for t in tactics_list if t["status"] == "blocked")

    return jsonify({
        "phases": list(phases.values()),
        "stats": {
            "total_tactics": total,
            "completed": completed,
            "in_progress": in_progress,
            "blocked": blocked,
            "not_started": total - completed - in_progress - blocked,
            "overall_progress": round((completed / total * 100) if total else 0)
        }
    })


# ===========================
# Routes — Tactics
# ===========================

@app.route("/api/tactics", methods=["POST"])
def create_tactic():
    data = request.json
    conn = get_db()
    cursor = conn.execute(
        """INSERT INTO tactics (initiative_id, name, description, status, effort, impact, due_date, notes)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
        (data["initiative_id"], data["name"], data.get("description", ""),
         data.get("status", "not_started"), data.get("effort", "medium"),
         data.get("impact", "medium"), data.get("due_date"), data.get("notes", ""))
    )
    conn.commit()
    tactic_id = cursor.lastrowid
    tactic = conn.execute("SELECT * FROM tactics WHERE id = ?", (tactic_id,)).fetchone()
    conn.close()
    return jsonify(dict(tactic)), 201


@app.route("/api/tactics/<int:tactic_id>", methods=["PUT"])
def update_tactic(tactic_id):
    data = request.json
    conn = get_db()
    conn.execute(
        """UPDATE tactics SET name=?, description=?, status=?, effort=?, impact=?,
           due_date=?, notes=?, updated_at=datetime('now')
           WHERE id=?""",
        (data["name"], data.get("description", ""), data.get("status", "not_started"),
         data.get("effort", "medium"), data.get("impact", "medium"),
         data.get("due_date"), data.get("notes", ""), tactic_id)
    )
    conn.commit()
    tactic = conn.execute("SELECT * FROM tactics WHERE id = ?", (tactic_id,)).fetchone()
    conn.close()
    return jsonify(dict(tactic))


@app.route("/api/tactics/<int:tactic_id>", methods=["DELETE"])
def delete_tactic(tactic_id):
    conn = get_db()
    conn.execute("DELETE FROM tactics WHERE id = ?", (tactic_id,))
    conn.commit()
    conn.close()
    return jsonify({"ok": True})


@app.route("/api/tactics/<int:tactic_id>/status", methods=["PATCH"])
def update_tactic_status(tactic_id):
    data = request.json
    conn = get_db()
    conn.execute(
        "UPDATE tactics SET status=?, updated_at=datetime('now') WHERE id=?",
        (data["status"], tactic_id)
    )
    conn.commit()
    conn.close()
    return jsonify({"ok": True})


# ===========================
# Routes — Content Agent
# ===========================

@app.route("/api/content/scan", methods=["POST"])
def scan_articles():
    """Scan for relevant articles across all watch topics."""
    data = request.json or {}
    custom_query = data.get("query", "")
    queries = [custom_query] if custom_query else WATCH_TOPICS[:4]  # Limit to avoid rate limits

    all_articles = []
    seen_titles = set()
    for q in queries:
        articles = fetch_news_articles(q, num_results=3)
        for a in articles:
            if a["title"] and a["title"] not in seen_titles:
                seen_titles.add(a["title"])
                all_articles.append(a)

    # Store in DB and analyze with Claude
    conn = get_db()
    stored = []
    for a in all_articles[:10]:  # Cap at 10
        # Check if already stored
        existing = conn.execute("SELECT id FROM articles WHERE title = ?", (a["title"],)).fetchone()
        if existing:
            continue

        # Analyze relevance with Claude (if key available)
        analysis = {"relevance_reason": "", "suggested_content_type": "blog_post", "suggested_angle": ""}
        if os.environ.get("OPENAI_API_KEY"):
            analysis = analyze_article_relevance(a)

        cursor = conn.execute(
            """INSERT INTO articles (title, url, source, published_at, summary, relevance_reason,
               suggested_content_type, suggested_angle, status)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'new')""",
            (a["title"], a["url"], a["source"], a["published_at"], a["summary"],
             analysis.get("relevance_reason", ""), analysis.get("suggested_content_type", "blog_post"),
             analysis.get("suggested_angle", ""))
        )
        stored.append({**a, "id": cursor.lastrowid, **analysis, "status": "new"})

    conn.commit()
    conn.close()
    return jsonify({"articles": stored, "total_found": len(all_articles), "new_stored": len(stored)})


@app.route("/api/content/articles")
def get_articles():
    """Get all stored articles."""
    conn = get_db()
    articles = conn.execute(
        "SELECT * FROM articles ORDER BY fetched_at DESC"
    ).fetchall()
    conn.close()
    return jsonify([dict(a) for a in articles])


@app.route("/api/content/articles/<int:article_id>", methods=["PATCH"])
def update_article_status(article_id):
    data = request.json
    conn = get_db()
    conn.execute("UPDATE articles SET status=? WHERE id=?", (data["status"], article_id))
    conn.commit()
    conn.close()
    return jsonify({"ok": True})


@app.route("/api/content/articles/<int:article_id>", methods=["DELETE"])
def delete_article(article_id):
    conn = get_db()
    conn.execute("DELETE FROM articles WHERE id = ?", (article_id,))
    conn.commit()
    conn.close()
    return jsonify({"ok": True})


@app.route("/api/content/draft", methods=["POST"])
def create_draft():
    """Generate a content draft from an article."""
    data = request.json
    article_id = data.get("article_id")
    content_type = data.get("content_type", "blog_post")
    custom_angle = data.get("custom_angle", "")

    conn = get_db()
    article = conn.execute("SELECT * FROM articles WHERE id = ?", (article_id,)).fetchone()
    if not article:
        conn.close()
        return jsonify({"error": "Article not found"}), 404

    article_dict = dict(article)
    body, err = draft_content(article_dict, content_type, custom_angle)
    if err:
        conn.close()
        return jsonify({"error": err}), 500

    cursor = conn.execute(
        """INSERT INTO drafts (article_id, title, content_type, body, status, initiative_id)
           VALUES (?, ?, ?, ?, 'draft', ?)""",
        (article_id, article_dict["title"], content_type, body, data.get("initiative_id"))
    )
    conn.execute("UPDATE articles SET status='drafted' WHERE id=?", (article_id,))
    conn.commit()
    draft_id = cursor.lastrowid
    draft = conn.execute("SELECT * FROM drafts WHERE id = ?", (draft_id,)).fetchone()
    conn.close()
    return jsonify(dict(draft)), 201


@app.route("/api/content/drafts")
def get_drafts():
    conn = get_db()
    drafts = conn.execute(
        """SELECT d.*, a.url as article_url, a.source as article_source
           FROM drafts d LEFT JOIN articles a ON d.article_id = a.id
           ORDER BY d.created_at DESC"""
    ).fetchall()
    conn.close()
    return jsonify([dict(d) for d in drafts])


@app.route("/api/content/drafts/<int:draft_id>", methods=["PUT"])
def update_draft(draft_id):
    data = request.json
    conn = get_db()
    conn.execute(
        """UPDATE drafts SET title=?, body=?, content_type=?, status=?, updated_at=datetime('now')
           WHERE id=?""",
        (data.get("title"), data.get("body"), data.get("content_type"), data.get("status", "draft"), draft_id)
    )
    conn.commit()
    draft = conn.execute("SELECT * FROM drafts WHERE id = ?", (draft_id,)).fetchone()
    conn.close()
    return jsonify(dict(draft))


@app.route("/api/content/drafts/<int:draft_id>", methods=["DELETE"])
def delete_draft(draft_id):
    conn = get_db()
    conn.execute("DELETE FROM drafts WHERE id = ?", (draft_id,))
    conn.commit()
    conn.close()
    return jsonify({"ok": True})


@app.route("/api/content/playbook")
def get_playbook():
    return jsonify({"content": CONTENT_PLAYBOOK})


@app.route("/api/initiatives")
def get_initiatives():
    conn = get_db()
    initiatives = conn.execute("SELECT id, name, phase FROM initiatives ORDER BY sort_order").fetchall()
    conn.close()
    return jsonify([dict(i) for i in initiatives])


if __name__ == "__main__":
    init_db()
    app.run(host="0.0.0.0", port=5000, debug=True)
