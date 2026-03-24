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

PLAYBOOK_PATH = os.path.join(os.path.dirname(__file__), "content_playbook.md")
def load_playbook():
    try:
        with open(PLAYBOOK_PATH, "r") as f:
            return f.read()
    except FileNotFoundError:
        return ""

CONTENT_PLAYBOOK = load_playbook()

WATCH_TOPICS = [
    "mParticle", "customer data platform CDP", "Rokt acquisition",
    "Hightouch CDP", "Braze marketing", "agentic AI marketing",
    "marketing data activation", "ROAS performance marketing",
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

        CREATE TABLE IF NOT EXISTS activities (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            initiative_id INTEGER NOT NULL,
            name TEXT NOT NULL,
            description TEXT,
            status TEXT DEFAULT 'not_started',
            effort TEXT DEFAULT 'medium',
            impact TEXT DEFAULT 'medium',
            due_date TEXT,
            completed_at TEXT,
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

        CREATE TABLE IF NOT EXISTS wins (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            description TEXT,
            category TEXT DEFAULT 'general',
            metric_value TEXT,
            metric_label TEXT,
            initiative_id INTEGER,
            date_achieved TEXT,
            created_at TEXT DEFAULT (datetime('now')),
            FOREIGN KEY (initiative_id) REFERENCES initiatives(id)
        );
    """)

    # Migrate: rename tactics table to activities if needed
    tables = [r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()]
    if "tactics" in tables and "activities" not in tables:
        conn.execute("ALTER TABLE tactics RENAME TO activities")
        conn.commit()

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
    conn.executemany("INSERT INTO initiatives (phase, name, description, dri, sort_order) VALUES (?, ?, ?, ?, ?)", initiatives)
    seed_activities(conn)


def seed_activities(conn):
    """Seed activities derived from the FY27 Next Steps doc."""
    activities = [
        # Messaging Pivot (initiative 1)
        (1, "Update QBR deck templates with 'Performance Made Easy' messaging", "", "not_started", "medium", "high", None),
        (1, "Revise sales one-pagers to remove CDP framing", "", "not_started", "medium", "high", None),
        (1, "Update LinkedIn company page and employee messaging guide", "", "not_started", "low", "medium", None),
        (1, "Refresh email templates with new performance narrative", "", "not_started", "low", "medium", None),
        (1, "Audit and update any live assets still using CDP frame", "", "not_started", "medium", "high", None),

        # Client NPS Survey Relaunch (initiative 2)
        (2, "Draft NPS/sentiment survey questions", "", "not_started", "medium", "high", None),
        (2, "Set up survey distribution platform and client list", "", "not_started", "medium", "medium", None),
        (2, "Send survey to client base", "", "not_started", "low", "high", None),
        (2, "Compile and analyze survey results", "", "not_started", "medium", "high", None),

        # Biweekly Outreach Motion (initiative 3)
        (3, "Define biweekly product update email template", "", "not_started", "low", "medium", None),
        (3, "Build Early Adoption program participant list", "", "not_started", "medium", "high", None),
        (3, "Send first biweekly product update", "", "not_started", "low", "medium", None),

        # Incentive Campaign for Case Studies (initiative 4)
        (4, "Draft case study incentive brief ($1K stipend offer)", "", "not_started", "medium", "high", None),
        (4, "Create internal campaign assets for CSM team", "", "not_started", "medium", "high", None),
        (4, "Present incentive program at GTM all-hands", "", "not_started", "low", "high", None),
        (4, "Track case study pipeline and stipend budget ($20-30K)", "", "not_started", "low", "medium", None),

        # Performance Proof Points (initiative 5)
        (5, "Reach out to Spotify for branded ROAS case study", "", "not_started", "medium", "high", None),
        (5, "Define incentive structure (early feature access, credits)", "", "not_started", "medium", "medium", None),
        (5, "Brief CSM team on testimonial ask and targets", "", "not_started", "low", "medium", None),
        (5, "Secure first client testimonial with concrete ROAS numbers", "", "not_started", "high", "high", None),

        # GTM All-Hands Speaking Slot (initiative 6)
        (6, "Secure speaking slot at next GTM all-hands", "", "not_started", "low", "high", None),
        (6, "Build presentation on Rokt/mParticle win-win narrative", "", "not_started", "medium", "high", None),
        (6, "Deliver GTM all-hands presentation", "", "not_started", "low", "high", None),

        # Product Demo Refresh (initiative 7)
        (7, "Coordinate with product team on agentic demo timeline", "", "not_started", "medium", "medium", None),
        (7, "Script YouTube-format demo video", "", "not_started", "high", "high", None),
        (7, "Produce and publish demo video", "", "not_started", "high", "high", None),

        # Competitive Media Review (initiative 8)
        (8, "Audit all external mParticle vs Hightouch materials", "", "not_started", "medium", "high", None),
        (8, "Flag content using outdated CDP framing", "", "not_started", "low", "medium", None),
        (8, "Update or remove flagged competitive materials", "", "not_started", "medium", "high", None),

        # Braze Partnership Motion (initiative 9)
        (9, "Identify Braze relationship owner internally", "", "not_started", "low", "medium", None),
        (9, "Draft joint marketing investment proposal", "", "not_started", "high", "high", None),
        (9, "Initiate co-branded case study discussion with Braze", "", "not_started", "medium", "high", None),
        (9, "Explore feature integration co-marketing opportunities", "", "not_started", "medium", "medium", None),

        # Snowflake + Databricks Strategy (initiative 10)
        (10, "Research Snowflake charitable/community programs", "", "not_started", "medium", "medium", None),
        (10, "Research Databricks charitable/community programs", "", "not_started", "medium", "medium", None),
        (10, "Pitch co-funded case study or joint logo opportunity", "", "not_started", "high", "high", None),

        # RFP Guide (initiative 11)
        (11, "Develop 'shingle approach' CDP strengths document", "", "not_started", "high", "high", None),
        (11, "Obtain Hightouch response doc for competitive analysis", "", "not_started", "medium", "high", None),
        (11, "Create RFP defense playbook for sales team", "", "not_started", "high", "high", None),

        # Hiring Announcements as Marketing (initiative 12)
        (12, "Post open mParticle roles on LinkedIn", "", "not_started", "low", "medium", None),
        (12, "Draft client-facing email framing hiring as investment signal", "", "not_started", "medium", "high", None),
        (12, "Send hiring-as-stability email to client base", "", "not_started", "low", "medium", None),

        # Thought Leadership Content (initiative 13)
        (13, "Outline thought leadership piece on acquisition journey", "", "not_started", "medium", "high", None),
        (13, "Draft article with Jillian Burnett byline", "", "not_started", "high", "high", None),
        (13, "Publish thought leadership externally", "", "not_started", "low", "high", None),
    ]
    conn.executemany(
        "INSERT INTO activities (initiative_id, name, description, status, effort, impact, due_date) VALUES (?, ?, ?, ?, ?, ?, ?)",
        activities
    )


# ===========================
# News / Article Fetching
# ===========================

def fetch_news_articles(query, num_results=5):
    newsapi_key = os.environ.get("NEWSAPI_KEY", "")
    if newsapi_key:
        return _fetch_newsapi(query, newsapi_key, num_results)
    gnews_key = os.environ.get("GNEWS_KEY", "")
    if gnews_key:
        return _fetch_gnews(query, gnews_key, num_results)
    return _fetch_gnews_free(query, num_results)

def _fetch_newsapi(query, api_key, num_results):
    from_date = (datetime.now() - timedelta(days=14)).strftime("%Y-%m-%d")
    params = urllib.parse.urlencode({"q": query, "from": from_date, "sortBy": "relevancy", "pageSize": num_results, "language": "en", "apiKey": api_key})
    try:
        req = urllib.request.Request(f"https://newsapi.org/v2/everything?{params}", headers={"User-Agent": "mParticleDashboard/1.0"})
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read().decode())
            return [{"title": a.get("title",""), "url": a.get("url",""), "source": a.get("source",{}).get("name",""), "published_at": a.get("publishedAt",""), "summary": a.get("description","")} for a in data.get("articles",[])[:num_results]]
    except Exception as e:
        print(f"NewsAPI error: {e}"); return []

def _fetch_gnews(query, api_key, num_results):
    params = urllib.parse.urlencode({"q": query, "lang": "en", "max": num_results, "token": api_key})
    try:
        req = urllib.request.Request(f"https://gnews.io/api/v4/search?{params}", headers={"User-Agent": "mParticleDashboard/1.0"})
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read().decode())
            return [{"title": a.get("title",""), "url": a.get("url",""), "source": a.get("source",{}).get("name",""), "published_at": a.get("publishedAt",""), "summary": a.get("description","")} for a in data.get("articles",[])[:num_results]]
    except Exception as e:
        print(f"GNews error: {e}"); return []

def _fetch_gnews_free(query, num_results):
    encoded = urllib.parse.quote(query)
    try:
        req = urllib.request.Request(f"https://news.google.com/rss/search?q={encoded}&hl=en-US&gl=US&ceid=US:en", headers={"User-Agent": "mParticleDashboard/1.0"})
        with urllib.request.urlopen(req, timeout=10) as resp:
            content = resp.read().decode()
            articles = []
            for item in content.split("<item>")[1:][:num_results]:
                articles.append({"title": _extract_xml_tag(item,"title"), "url": _extract_xml_tag(item,"link"), "source": _extract_xml_tag(item,"source"), "published_at": _extract_xml_tag(item,"pubDate"), "summary": ""})
            return articles
    except Exception as e:
        print(f"Google News RSS error: {e}"); return []

def _extract_xml_tag(text, tag):
    start = text.find(f"<{tag}")
    if start == -1: return ""
    start = text.find(">", start) + 1
    end = text.find(f"</{tag}>", start)
    if end == -1: return ""
    value = text[start:end].strip()
    if value.startswith("<![CDATA["): value = value[9:]
    if value.endswith("]]>"): value = value[:-3]
    return value


# ===========================
# OpenAI API for Content Drafting
# ===========================

def call_llm(system_prompt, user_prompt):
    api_key = os.environ.get("OPENAI_API_KEY", "")
    if not api_key:
        return None, "OPENAI_API_KEY not set. Add it in Replit Secrets."
    headers = {"Content-Type": "application/json", "Authorization": f"Bearer {api_key}"}
    payload = json.dumps({"model": "gpt-4o", "max_tokens": 2000, "messages": [{"role": "system", "content": system_prompt}, {"role": "user", "content": user_prompt}]}).encode()
    try:
        req = urllib.request.Request("https://api.openai.com/v1/chat/completions", data=payload, headers=headers, method="POST")
        with urllib.request.urlopen(req, timeout=60) as resp:
            data = json.loads(resp.read().decode())
            return data.get("choices",[{}])[0].get("message",{}).get("content",""), None
    except urllib.error.HTTPError as e:
        return None, f"OpenAI API error ({e.code}): {e.read().decode()}"
    except Exception as e:
        return None, f"OpenAI API error: {str(e)}"

def analyze_article_relevance(article):
    system = f"""You are a marketing content strategist for mParticle (owned by Rokt).
Use this playbook: {CONTENT_PLAYBOOK}

Respond in JSON: relevance_reason, suggested_content_type (linkedin_post/blog_post/thought_leadership/client_email/internal_brief/competitive_response), suggested_angle"""
    user = f"Analyze for mParticle content opportunities:\nTitle: {article['title']}\nSource: {article['source']}\nSummary: {article['summary']}\nURL: {article['url']}"
    text, err = call_llm(system, user)
    if err:
        return {"relevance_reason": "Could not analyze — " + err, "suggested_content_type": "blog_post", "suggested_angle": ""}
    try:
        cleaned = text.strip()
        if cleaned.startswith("```"): cleaned = cleaned.split("\n",1)[1].rsplit("```",1)[0]
        return json.loads(cleaned)
    except json.JSONDecodeError:
        return {"relevance_reason": text[:300], "suggested_content_type": "blog_post", "suggested_angle": ""}

def draft_content(article, content_type, custom_angle=""):
    type_instructions = {
        "linkedin_post": "Write a LinkedIn post (150-250 words). Professional but engaging. Hook, insight, CTA. 2-3 hashtags max.",
        "blog_post": "Write a blog post (500-800 words). Compelling headline, intro hook, 2-3 sections, conclusion.",
        "thought_leadership": "Write a thought leadership article (600-1000 words) for senior exec byline (Jillian Burnett). Authoritative, forward-looking.",
        "client_email": "Write a client-facing email (150-250 words). Warm, direct, results-focused. Clear subject line and CTA.",
        "internal_brief": "Write an internal brief (100-200 words). Concise, action-oriented.",
        "competitive_response": "Write a competitive response brief (300-500 words). Counter-narrative and talking points.",
    }
    system = f"""You are a senior marketing content writer for mParticle (owned by Rokt).
Follow this playbook strictly: {CONTENT_PLAYBOOK}
Rules: Never use "CDP" as primary descriptor. Lead with "Performance Made Easy". Back claims with specifics."""
    angle_text = f"\nAngle: {custom_angle}" if custom_angle else ""
    user = f"Draft content from this article:\nTitle: {article['title']}\nSource: {article['source']}\nSummary: {article['summary']}\nURL: {article['url']}\n\nType: {content_type}\n{type_instructions.get(content_type,'')}{angle_text}\n\nWrite now. Start with headline/subject."
    text, err = call_llm(system, user)
    return (text, None) if not err else (None, err)


# ===========================
# Routes — Pages
# ===========================

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/content")
def content_agent():
    return render_template("content.html")

@app.route("/performance")
def performance_page():
    return render_template("performance.html")


# ===========================
# Routes — Dashboard API
# ===========================

@app.route("/api/dashboard")
def dashboard_data():
    conn = get_db()
    initiatives = conn.execute("SELECT * FROM initiatives ORDER BY sort_order").fetchall()
    all_activities = conn.execute("SELECT * FROM activities ORDER BY created_at DESC").fetchall()
    conn.close()

    initiatives_list = [dict(r) for r in initiatives]
    activities_list = [dict(r) for r in all_activities]

    by_init = {}
    for t in activities_list:
        by_init.setdefault(t["initiative_id"], []).append(t)

    phases = {}
    for init in initiatives_list:
        phase = init["phase"]
        if phase not in phases:
            phases[phase] = {"name": phase, "initiatives": [], "total_activities": 0, "completed_activities": 0}
        acts = by_init.get(init["id"], [])
        done = sum(1 for a in acts if a["status"] == "completed")
        init["activities"] = acts
        init["activity_count"] = len(acts)
        init["completed_count"] = done
        init["progress"] = round((done / len(acts) * 100) if acts else 0)
        phases[phase]["initiatives"].append(init)
        phases[phase]["total_activities"] += len(acts)
        phases[phase]["completed_activities"] += done

    for p in phases.values():
        p["progress"] = round((p["completed_activities"] / p["total_activities"] * 100) if p["total_activities"] else 0)

    total = len(activities_list)
    completed = sum(1 for t in activities_list if t["status"] == "completed")
    in_progress = sum(1 for t in activities_list if t["status"] == "in_progress")
    blocked = sum(1 for t in activities_list if t["status"] == "blocked")

    return jsonify({
        "phases": list(phases.values()),
        "stats": {
            "total_activities": total, "completed": completed, "in_progress": in_progress,
            "blocked": blocked, "not_started": total - completed - in_progress - blocked,
            "overall_progress": round((completed / total * 100) if total else 0)
        }
    })


# ===========================
# Routes — Activities
# ===========================

@app.route("/api/activities", methods=["POST"])
def create_activity():
    data = request.json
    conn = get_db()
    cursor = conn.execute(
        "INSERT INTO activities (initiative_id, name, description, status, effort, impact, due_date, notes) VALUES (?,?,?,?,?,?,?,?)",
        (data["initiative_id"], data["name"], data.get("description",""), data.get("status","not_started"),
         data.get("effort","medium"), data.get("impact","medium"), data.get("due_date"), data.get("notes","")))
    conn.commit()
    activity = conn.execute("SELECT * FROM activities WHERE id=?", (cursor.lastrowid,)).fetchone()
    conn.close()
    return jsonify(dict(activity)), 201

@app.route("/api/activities/<int:aid>", methods=["PUT"])
def update_activity(aid):
    data = request.json
    completed_at = data.get("completed_at")
    if data.get("status") == "completed" and not completed_at:
        completed_at = datetime.now().strftime("%Y-%m-%d")
    elif data.get("status") != "completed":
        completed_at = None
    conn = get_db()
    conn.execute("UPDATE activities SET name=?,description=?,status=?,effort=?,impact=?,due_date=?,completed_at=?,notes=?,updated_at=datetime('now') WHERE id=?",
        (data["name"], data.get("description",""), data.get("status","not_started"), data.get("effort","medium"),
         data.get("impact","medium"), data.get("due_date"), completed_at, data.get("notes",""), aid))
    conn.commit()
    activity = conn.execute("SELECT * FROM activities WHERE id=?", (aid,)).fetchone()
    conn.close()
    return jsonify(dict(activity))

@app.route("/api/activities/<int:aid>", methods=["DELETE"])
def delete_activity(aid):
    conn = get_db()
    conn.execute("DELETE FROM activities WHERE id=?", (aid,))
    conn.commit(); conn.close()
    return jsonify({"ok": True})

@app.route("/api/activities/<int:aid>/status", methods=["PATCH"])
def update_activity_status(aid):
    data = request.json
    new_status = data["status"]
    completed_at = data.get("completed_at")
    conn = get_db()
    if new_status == "completed" and not completed_at:
        completed_at = datetime.now().strftime("%Y-%m-%d")
    if new_status != "completed":
        completed_at = None
    conn.execute("UPDATE activities SET status=?,completed_at=?,updated_at=datetime('now') WHERE id=?",
                 (new_status, completed_at, aid))
    conn.commit(); conn.close()
    return jsonify({"ok": True})


# ===========================
# Routes — Performance & Wins
# ===========================

@app.route("/api/wins", methods=["GET"])
def get_wins():
    conn = get_db()
    wins = conn.execute("SELECT w.*, i.name as initiative_name, i.phase as initiative_phase FROM wins w LEFT JOIN initiatives i ON w.initiative_id=i.id ORDER BY w.date_achieved DESC, w.created_at DESC").fetchall()
    conn.close()
    return jsonify([dict(w) for w in wins])

@app.route("/api/wins", methods=["POST"])
def create_win():
    data = request.json
    conn = get_db()
    cursor = conn.execute(
        "INSERT INTO wins (title,description,category,metric_value,metric_label,initiative_id,date_achieved) VALUES (?,?,?,?,?,?,?)",
        (data["title"], data.get("description",""), data.get("category","general"), data.get("metric_value",""),
         data.get("metric_label",""), data.get("initiative_id"), data.get("date_achieved")))
    conn.commit()
    win = conn.execute("SELECT * FROM wins WHERE id=?", (cursor.lastrowid,)).fetchone()
    conn.close()
    return jsonify(dict(win)), 201

@app.route("/api/wins/<int:wid>", methods=["PUT"])
def update_win(wid):
    data = request.json
    conn = get_db()
    conn.execute("UPDATE wins SET title=?,description=?,category=?,metric_value=?,metric_label=?,initiative_id=?,date_achieved=? WHERE id=?",
        (data["title"], data.get("description",""), data.get("category","general"), data.get("metric_value",""),
         data.get("metric_label",""), data.get("initiative_id"), data.get("date_achieved"), wid))
    conn.commit()
    win = conn.execute("SELECT * FROM wins WHERE id=?", (wid,)).fetchone()
    conn.close()
    return jsonify(dict(win))

@app.route("/api/wins/<int:wid>", methods=["DELETE"])
def delete_win(wid):
    conn = get_db()
    conn.execute("DELETE FROM wins WHERE id=?", (wid,))
    conn.commit(); conn.close()
    return jsonify({"ok": True})


# ===========================
# Routes — Content Agent
# ===========================

@app.route("/api/content/scan", methods=["POST"])
def scan_articles():
    data = request.json or {}
    queries = [data["query"]] if data.get("query") else WATCH_TOPICS[:4]
    all_articles, seen = [], set()
    for q in queries:
        for a in fetch_news_articles(q, num_results=3):
            if a["title"] and a["title"] not in seen:
                seen.add(a["title"]); all_articles.append(a)
    conn = get_db()
    stored = []
    for a in all_articles[:10]:
        if conn.execute("SELECT id FROM articles WHERE title=?", (a["title"],)).fetchone(): continue
        analysis = {"relevance_reason":"", "suggested_content_type":"blog_post", "suggested_angle":""}
        if os.environ.get("OPENAI_API_KEY"): analysis = analyze_article_relevance(a)
        cursor = conn.execute("INSERT INTO articles (title,url,source,published_at,summary,relevance_reason,suggested_content_type,suggested_angle,status) VALUES (?,?,?,?,?,?,?,?,'new')",
            (a["title"],a["url"],a["source"],a["published_at"],a["summary"],analysis.get("relevance_reason",""),analysis.get("suggested_content_type","blog_post"),analysis.get("suggested_angle","")))
        stored.append({**a, "id": cursor.lastrowid, **analysis, "status": "new"})
    conn.commit(); conn.close()
    return jsonify({"articles": stored, "total_found": len(all_articles), "new_stored": len(stored)})

@app.route("/api/content/articles")
def get_articles():
    conn = get_db()
    articles = conn.execute("SELECT * FROM articles ORDER BY fetched_at DESC").fetchall()
    conn.close()
    return jsonify([dict(a) for a in articles])

@app.route("/api/content/articles/<int:aid>", methods=["PATCH"])
def update_article_status(aid):
    conn = get_db()
    conn.execute("UPDATE articles SET status=? WHERE id=?", (request.json["status"], aid))
    conn.commit(); conn.close()
    return jsonify({"ok": True})

@app.route("/api/content/articles/<int:aid>", methods=["DELETE"])
def delete_article(aid):
    conn = get_db()
    conn.execute("DELETE FROM articles WHERE id=?", (aid,))
    conn.commit(); conn.close()
    return jsonify({"ok": True})

@app.route("/api/content/draft", methods=["POST"])
def create_draft():
    data = request.json
    conn = get_db()
    article = conn.execute("SELECT * FROM articles WHERE id=?", (data.get("article_id"),)).fetchone()
    if not article: conn.close(); return jsonify({"error": "Article not found"}), 404
    ad = dict(article)
    body, err = draft_content(ad, data.get("content_type","blog_post"), data.get("custom_angle",""))
    if err: conn.close(); return jsonify({"error": err}), 500
    cursor = conn.execute("INSERT INTO drafts (article_id,title,content_type,body,status,initiative_id) VALUES (?,?,?,?,'draft',?)",
        (ad["id"], ad["title"], data.get("content_type","blog_post"), body, data.get("initiative_id")))
    conn.execute("UPDATE articles SET status='drafted' WHERE id=?", (ad["id"],))
    conn.commit()
    draft = conn.execute("SELECT * FROM drafts WHERE id=?", (cursor.lastrowid,)).fetchone()
    conn.close()
    return jsonify(dict(draft)), 201

@app.route("/api/content/drafts")
def get_drafts():
    conn = get_db()
    drafts = conn.execute("SELECT d.*,a.url as article_url,a.source as article_source FROM drafts d LEFT JOIN articles a ON d.article_id=a.id ORDER BY d.created_at DESC").fetchall()
    conn.close()
    return jsonify([dict(d) for d in drafts])

@app.route("/api/content/drafts/<int:did>", methods=["PUT"])
def update_draft(did):
    data = request.json
    conn = get_db()
    conn.execute("UPDATE drafts SET title=?,body=?,content_type=?,status=?,updated_at=datetime('now') WHERE id=?",
        (data.get("title"),data.get("body"),data.get("content_type"),data.get("status","draft"),did))
    conn.commit()
    draft = conn.execute("SELECT * FROM drafts WHERE id=?", (did,)).fetchone()
    conn.close()
    return jsonify(dict(draft))

@app.route("/api/content/drafts/<int:did>", methods=["DELETE"])
def delete_draft(did):
    conn = get_db()
    conn.execute("DELETE FROM drafts WHERE id=?", (did,))
    conn.commit(); conn.close()
    return jsonify({"ok": True})

@app.route("/api/content/playbook")
def get_playbook():
    return jsonify({"content": CONTENT_PLAYBOOK})

@app.route("/api/initiatives")
def get_initiatives():
    conn = get_db()
    initiatives = conn.execute("SELECT id,name,phase FROM initiatives ORDER BY sort_order").fetchall()
    conn.close()
    return jsonify([dict(i) for i in initiatives])


if __name__ == "__main__":
    init_db()
    app.run(host="0.0.0.0", port=5000, debug=True)
