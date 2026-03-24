let allWins = [];
let initiatives = [];

async function init() {
    await Promise.all([loadWins(), loadInitiatives()]);
}

async function loadWins() {
    const res = await fetch("/api/wins");
    allWins = await res.json();
    renderWins();
    updateStats();
}

async function loadInitiatives() {
    const res = await fetch("/api/initiatives");
    initiatives = await res.json();
    const sel = document.getElementById("winInitiative");
    sel.innerHTML = '<option value="">-- None --</option>';
    initiatives.forEach(i => {
        sel.innerHTML += `<option value="${i.id}">[${i.phase}] ${i.name}</option>`;
    });
}

function updateStats() {
    document.getElementById("totalWins").textContent = allWins.length;
    document.getElementById("metricWins").textContent = allWins.filter(w => w.metric_value).length;
}

function renderWins() {
    const container = document.getElementById("winsList");
    const filter = document.getElementById("categoryFilter").value;
    let filtered = filter === "all" ? allWins : allWins.filter(w => w.category === filter);

    if (filtered.length === 0) {
        container.innerHTML = `<div class="empty-state">${allWins.length === 0
            ? "No wins logged yet. Start capturing your team's achievements."
            : "No wins in this category."}</div>`;
        return;
    }

    container.innerHTML = filtered.map(w => {
        const dateStr = w.date_achieved
            ? new Date(w.date_achieved).toLocaleDateString("en-US", { month: "short", day: "numeric", year: "numeric" })
            : "";
        const catLabel = (w.category || "general").replace(/_/g, " ");

        return `
            <div class="win-card">
                <div class="win-actions">
                    <button onclick="openEditWin(${w.id})">Edit</button>
                    <button class="delete" onclick="deleteWin(${w.id})">Delete</button>
                </div>
                <div class="win-card-top">
                    <span class="win-category ${w.category}">${catLabel}</span>
                    ${dateStr ? `<span class="win-date">${dateStr}</span>` : ""}
                </div>
                <div class="win-title">${escHtml(w.title)}</div>
                ${w.description ? `<div class="win-desc">${escHtml(w.description)}</div>` : ""}
                ${w.metric_value ? `
                    <div class="win-metric">
                        <span class="win-metric-value">${escHtml(w.metric_value)}</span>
                        ${w.metric_label ? `<span class="win-metric-label">${escHtml(w.metric_label)}</span>` : ""}
                    </div>
                ` : ""}
                ${w.initiative_name ? `<span class="win-initiative-tag">${escHtml(w.initiative_name)}</span>` : ""}
            </div>
        `;
    }).join("");
}

// --- Modal ---

function openWinModal() {
    document.getElementById("winModalTitle").textContent = "Log a Win";
    document.getElementById("winForm").reset();
    document.getElementById("winId").value = "";
    document.getElementById("winDate").value = new Date().toISOString().split("T")[0];
    document.getElementById("winModal").classList.add("open");
}

function openEditWin(winId) {
    const win = allWins.find(w => w.id === winId);
    if (!win) return;

    document.getElementById("winModalTitle").textContent = "Edit Win";
    document.getElementById("winId").value = win.id;
    document.getElementById("winTitle").value = win.title;
    document.getElementById("winDesc").value = win.description || "";
    document.getElementById("winCategory").value = win.category || "general";
    document.getElementById("winDate").value = win.date_achieved || "";
    document.getElementById("winInitiative").value = win.initiative_id || "";
    document.getElementById("winMetricValue").value = win.metric_value || "";
    document.getElementById("winMetricLabel").value = win.metric_label || "";
    document.getElementById("winModal").classList.add("open");
}

function closeWinModal() {
    document.getElementById("winModal").classList.remove("open");
}

async function saveWin(e) {
    e.preventDefault();
    const id = document.getElementById("winId").value;
    const data = {
        title: document.getElementById("winTitle").value,
        description: document.getElementById("winDesc").value,
        category: document.getElementById("winCategory").value,
        date_achieved: document.getElementById("winDate").value || null,
        initiative_id: document.getElementById("winInitiative").value || null,
        metric_value: document.getElementById("winMetricValue").value,
        metric_label: document.getElementById("winMetricLabel").value,
    };

    if (id) {
        await fetch(`/api/wins/${id}`, {
            method: "PUT",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(data)
        });
    } else {
        await fetch("/api/wins", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(data)
        });
    }

    closeWinModal();
    loadWins();
}

async function deleteWin(winId) {
    if (!confirm("Delete this win?")) return;
    await fetch(`/api/wins/${winId}`, { method: "DELETE" });
    loadWins();
}

function escHtml(str) {
    if (!str) return "";
    const div = document.createElement("div");
    div.textContent = str;
    return div.innerHTML;
}

document.getElementById("winModal").addEventListener("click", (e) => {
    if (e.target === e.currentTarget) closeWinModal();
});
document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") closeWinModal();
});

init();
