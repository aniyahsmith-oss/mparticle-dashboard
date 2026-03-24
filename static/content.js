let allArticles = [];
let allDrafts = [];
let initiatives = [];
let currentDraftArticle = null;

// ===========================
// Init
// ===========================

async function init() {
    await Promise.all([loadArticles(), loadDrafts(), loadInitiatives()]);
    loadPlaybook();
    checkApiKey();
}

async function checkApiKey() {
    // Simple check: try scanning with empty to see if we get the warning in results
    // We'll just show the warning by default and hide it if drafting works
    document.getElementById("apiWarning").style.display = "block";
}

// ===========================
// Data Loading
// ===========================

async function loadArticles() {
    const res = await fetch("/api/content/articles");
    allArticles = await res.json();
    renderArticles();
}

async function loadDrafts() {
    const res = await fetch("/api/content/drafts");
    allDrafts = await res.json();
    renderDrafts();
}

async function loadInitiatives() {
    const res = await fetch("/api/initiatives");
    initiatives = await res.json();
    populateInitiativeDropdown();
}

async function loadPlaybook() {
    const res = await fetch("/api/content/playbook");
    const data = await res.json();
    const el = document.getElementById("playbookContent");
    el.textContent = data.content;
}

function populateInitiativeDropdown() {
    const sel = document.getElementById("draftInitiative");
    sel.innerHTML = '<option value="">— None —</option>';
    initiatives.forEach(i => {
        sel.innerHTML += `<option value="${i.id}">[${i.phase}] ${i.name}</option>`;
    });
}

// ===========================
// Article Scanning
// ===========================

async function scanArticles() {
    const btn = document.getElementById("scanBtn");
    const controls = btn.closest(".content-controls");
    controls.classList.add("scanning");
    btn.innerHTML = '<span class="scan-icon">&#9889;</span> Scanning...';

    try {
        const res = await fetch("/api/content/scan", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({})
        });
        const data = await res.json();
        await loadArticles();

        if (data.new_stored === 0 && data.total_found > 0) {
            btn.innerHTML = '<span class="scan-icon">&#10003;</span> Up to date';
        } else {
            btn.innerHTML = `<span class="scan-icon">&#10003;</span> Found ${data.new_stored} new`;
        }
    } catch (e) {
        btn.innerHTML = '<span class="scan-icon">&#10007;</span> Error';
    }

    setTimeout(() => {
        controls.classList.remove("scanning");
        btn.innerHTML = '<span class="scan-icon">&#9889;</span> Scan for Content Opportunities';
    }, 2000);
}

async function scanCustom() {
    const query = document.getElementById("customQuery").value.trim();
    if (!query) return;

    const btn = document.getElementById("scanBtn");
    const controls = btn.closest(".content-controls");
    controls.classList.add("scanning");

    try {
        const res = await fetch("/api/content/scan", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ query })
        });
        await loadArticles();
    } catch (e) {
        console.error(e);
    }

    controls.classList.remove("scanning");
    document.getElementById("customQuery").value = "";
}

// ===========================
// Rendering — Articles
// ===========================

function renderArticles() {
    const container = document.getElementById("articlesList");
    const filter = document.getElementById("articleFilter").value;

    let filtered = allArticles;
    if (filter !== "all") {
        filtered = allArticles.filter(a => a.status === filter);
    }

    if (filtered.length === 0) {
        container.innerHTML = `<div class="empty-state">
            ${allArticles.length === 0
                ? 'Click "Scan for Content Opportunities" to discover relevant articles'
                : 'No articles match this filter'}
        </div>`;
        return;
    }

    container.innerHTML = filtered.map(a => {
        const dateStr = a.published_at
            ? new Date(a.published_at).toLocaleDateString("en-US", { month: "short", day: "numeric" })
            : "";
        const contentType = (a.suggested_content_type || "").replace(/_/g, " ");

        return `
            <div class="article-card ${a.status === 'dismissed' ? 'dismissed' : ''}" data-id="${a.id}">
                <div class="article-top">
                    <span class="article-source">${escHtml(a.source || "Unknown")}</span>
                    <div style="display:flex;gap:8px;align-items:center;">
                        <span class="article-status ${a.status}">${a.status}</span>
                        ${dateStr ? `<span class="article-date">${dateStr}</span>` : ""}
                    </div>
                </div>
                <div class="article-title">
                    <a href="${escHtml(a.url)}" target="_blank" rel="noopener">${escHtml(a.title)}</a>
                </div>
                ${a.summary ? `<div class="article-summary">${escHtml(a.summary)}</div>` : ""}
                ${a.relevance_reason ? `
                    <div class="article-analysis">
                        <div class="analysis-label">Why this matters</div>
                        <div class="analysis-text">${escHtml(a.relevance_reason)}</div>
                    </div>
                ` : ""}
                ${a.suggested_content_type ? `
                    <div class="article-suggested">
                        <span class="suggested-type">${contentType}</span>
                        ${a.suggested_angle ? `<span class="suggested-angle">${escHtml(a.suggested_angle)}</span>` : ""}
                    </div>
                ` : ""}
                <div class="article-actions">
                    ${a.status !== 'dismissed' ? `
                        <button class="btn btn-draft" onclick="openDraftModal(${a.id})">Draft Content</button>
                        <button class="btn btn-dismiss" onclick="dismissArticle(${a.id})">Dismiss</button>
                    ` : `
                        <button class="btn btn-dismiss" onclick="restoreArticle(${a.id})">Restore</button>
                    `}
                </div>
            </div>
        `;
    }).join("");
}

function filterArticles() { renderArticles(); }

async function dismissArticle(id) {
    await fetch(`/api/content/articles/${id}`, {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ status: "dismissed" })
    });
    await loadArticles();
}

async function restoreArticle(id) {
    await fetch(`/api/content/articles/${id}`, {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ status: "new" })
    });
    await loadArticles();
}

// ===========================
// Rendering — Drafts
// ===========================

function renderDrafts() {
    const container = document.getElementById("draftsList");

    if (allDrafts.length === 0) {
        container.innerHTML = '<div class="empty-state">No drafts yet. Generate content from the Articles tab.</div>';
        return;
    }

    container.innerHTML = allDrafts.map(d => {
        const type = (d.content_type || "blog_post").replace(/_/g, " ");
        const preview = (d.body || "").substring(0, 200) + "...";
        const date = new Date(d.created_at).toLocaleDateString("en-US", { month: "short", day: "numeric", hour: "numeric", minute: "2-digit" });

        return `
            <div class="draft-card" onclick="openEditDraft(${d.id})">
                <div class="draft-card-header">
                    <span class="draft-card-title">${escHtml(d.title)}</span>
                    <span class="draft-type-badge ${d.content_type}">${type}</span>
                </div>
                <div class="draft-card-preview">${escHtml(preview)}</div>
                <div class="draft-card-meta">
                    <span>${date}</span>
                    ${d.article_source ? `<span>Source: ${escHtml(d.article_source)}</span>` : ""}
                    <span>Status: ${d.status}</span>
                </div>
            </div>
        `;
    }).join("");
}

// ===========================
// Draft Modal — Generate
// ===========================

function openDraftModal(articleId) {
    currentDraftArticle = allArticles.find(a => a.id === articleId);
    if (!currentDraftArticle) return;

    document.getElementById("draftModalTitle").textContent = "Generate Content";
    document.getElementById("draftArticlePreview").innerHTML = `
        <div class="article-preview-title">${escHtml(currentDraftArticle.title)}</div>
        <div class="article-preview-source">${escHtml(currentDraftArticle.source || "")} ${currentDraftArticle.published_at ? "· " + new Date(currentDraftArticle.published_at).toLocaleDateString() : ""}</div>
        ${currentDraftArticle.summary ? `<div class="article-preview-summary">${escHtml(currentDraftArticle.summary)}</div>` : ""}
    `;

    // Pre-select suggested content type
    if (currentDraftArticle.suggested_content_type) {
        document.getElementById("draftContentType").value = currentDraftArticle.suggested_content_type;
    }
    if (currentDraftArticle.suggested_angle) {
        document.getElementById("draftAngle").value = currentDraftArticle.suggested_angle;
    }

    document.getElementById("draftConfig").style.display = "block";
    document.getElementById("draftOutput").style.display = "none";
    document.getElementById("draftLoading").style.display = "none";
    document.getElementById("draftModal").classList.add("open");
}

function closeDraftModal() {
    document.getElementById("draftModal").classList.remove("open");
    currentDraftArticle = null;
}

async function generateDraft() {
    if (!currentDraftArticle) return;

    document.getElementById("draftConfig").style.display = "none";
    document.getElementById("draftLoading").style.display = "block";
    document.getElementById("draftOutput").style.display = "none";

    const contentType = document.getElementById("draftContentType").value;
    const initiativeId = document.getElementById("draftInitiative").value || null;
    const customAngle = document.getElementById("draftAngle").value;

    try {
        const res = await fetch("/api/content/draft", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                article_id: currentDraftArticle.id,
                content_type: contentType,
                initiative_id: initiativeId ? parseInt(initiativeId) : null,
                custom_angle: customAngle
            })
        });

        const data = await res.json();
        if (res.ok) {
            document.getElementById("draftBody").value = data.body;
            document.getElementById("draftLoading").style.display = "none";
            document.getElementById("draftOutput").style.display = "block";
            document.getElementById("apiWarning").style.display = "none";
            await loadArticles();
            await loadDrafts();
        } else {
            document.getElementById("draftLoading").style.display = "none";
            document.getElementById("draftConfig").style.display = "block";
            alert("Error: " + (data.error || "Unknown error"));
        }
    } catch (e) {
        document.getElementById("draftLoading").style.display = "none";
        document.getElementById("draftConfig").style.display = "block";
        alert("Network error: " + e.message);
    }
}

async function regenerateDraft() {
    document.getElementById("draftOutput").style.display = "none";
    document.getElementById("draftConfig").style.display = "block";
}

function copyDraft() {
    const body = document.getElementById("draftBody").value;
    navigator.clipboard.writeText(body).then(() => {
        const btn = event.target;
        btn.textContent = "Copied!";
        setTimeout(() => btn.textContent = "Copy to Clipboard", 1500);
    });
}

async function saveDraftEdit() {
    // The draft is already saved from generation. This saves any edits.
    const body = document.getElementById("draftBody").value;
    const latest = allDrafts[0]; // Most recent draft
    if (!latest) return;

    await fetch(`/api/content/drafts/${latest.id}`, {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
            title: latest.title,
            body: body,
            content_type: latest.content_type,
            status: "draft"
        })
    });

    await loadDrafts();
    closeDraftModal();
}

// ===========================
// Edit Draft Modal
// ===========================

let editingDraftId = null;

function openEditDraft(draftId) {
    const draft = allDrafts.find(d => d.id === draftId);
    if (!draft) return;

    editingDraftId = draftId;
    document.getElementById("editDraftTitle").textContent = draft.title;
    document.getElementById("editDraftBody").value = draft.body || "";
    document.getElementById("editDraftMeta").innerHTML = `
        <span>Type: ${(draft.content_type || "").replace(/_/g, " ")}</span>
        <span>Created: ${new Date(draft.created_at).toLocaleDateString()}</span>
        ${draft.article_source ? `<span>Source: ${draft.article_source}</span>` : ""}
        ${draft.article_url ? `<a href="${draft.article_url}" target="_blank" rel="noopener" style="color:var(--pink)">View article</a>` : ""}
    `;
    document.getElementById("editDraftModal").classList.add("open");
}

function closeEditDraftModal() {
    document.getElementById("editDraftModal").classList.remove("open");
    editingDraftId = null;
}

function copyEditDraft() {
    const body = document.getElementById("editDraftBody").value;
    navigator.clipboard.writeText(body).then(() => {
        const btn = event.target;
        btn.textContent = "Copied!";
        setTimeout(() => btn.textContent = "Copy to Clipboard", 1500);
    });
}

async function saveEditedDraft() {
    if (!editingDraftId) return;
    const draft = allDrafts.find(d => d.id === editingDraftId);
    if (!draft) return;

    await fetch(`/api/content/drafts/${editingDraftId}`, {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
            title: draft.title,
            body: document.getElementById("editDraftBody").value,
            content_type: draft.content_type,
            status: "draft"
        })
    });

    await loadDrafts();
    closeEditDraftModal();
}

// ===========================
// View Switching
// ===========================

function switchView(view) {
    document.querySelectorAll(".toggle-btn").forEach(b => b.classList.remove("active"));
    document.querySelector(`.toggle-btn[data-view="${view}"]`).classList.add("active");
    document.querySelectorAll(".view-panel").forEach(p => p.classList.remove("active"));
    document.getElementById(`${view}View`).classList.add("active");
}

// ===========================
// Utilities
// ===========================

function escHtml(str) {
    if (!str) return "";
    const div = document.createElement("div");
    div.textContent = str;
    return div.innerHTML;
}

// Close modals on overlay click
document.getElementById("draftModal").addEventListener("click", (e) => {
    if (e.target === e.currentTarget) closeDraftModal();
});
document.getElementById("editDraftModal").addEventListener("click", (e) => {
    if (e.target === e.currentTarget) closeEditDraftModal();
});
document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") {
        closeDraftModal();
        closeEditDraftModal();
    }
});

// Init
init();
