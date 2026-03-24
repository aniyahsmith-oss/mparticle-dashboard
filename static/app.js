let dashboardData = null;

async function fetchDashboard() {
    const res = await fetch("/api/dashboard");
    dashboardData = await res.json();
    renderStats(dashboardData.stats);
    renderPhases(dashboardData.phases);
    document.getElementById("lastUpdated").textContent = new Date().toLocaleDateString("en-US", {
        month: "short", day: "numeric", year: "numeric"
    });
}

function renderStats(stats) {
    document.getElementById("overallProgress").textContent = stats.overall_progress + "%";
    document.getElementById("overallBar").style.width = stats.overall_progress + "%";
    document.getElementById("totalTactics").textContent = stats.total_tactics;
    document.getElementById("completedCount").textContent = stats.completed;
    document.getElementById("inProgressCount").textContent = stats.in_progress;
    document.getElementById("blockedCount").textContent = stats.blocked;
    document.getElementById("notStartedCount").textContent = stats.not_started;
}

function getPhaseClass(phaseName) {
    if (phaseName.toLowerCase().includes("immediate")) return "immediate";
    if (phaseName.toLowerCase().includes("short")) return "short-term";
    return "mid-term";
}

function renderPhases(phases) {
    const container = document.getElementById("phasesContainer");
    container.innerHTML = phases.map(phase => {
        const cls = getPhaseClass(phase.name);
        return `
            <section class="phase-section">
                <div class="phase-header">
                    <span class="phase-label ${cls}">${phase.name}</span>
                    <div class="phase-progress">
                        <div class="phase-bar">
                            <div class="phase-bar-fill ${cls}" style="width: ${phase.progress}%"></div>
                        </div>
                        <span class="phase-pct">${phase.progress}%</span>
                    </div>
                </div>
                ${phase.initiatives.map(init => renderInitiative(init)).join("")}
            </section>
        `;
    }).join("");
}

function renderInitiative(init) {
    return `
        <div class="initiative-card" data-init-id="${init.id}">
            <div class="init-header" onclick="toggleInit(${init.id})">
                <div class="init-left">
                    <span class="init-expand" id="expand-${init.id}">&#9654;</span>
                    <span class="init-name">${init.name}</span>
                    <span class="init-dri">${init.dri}</span>
                </div>
                <div class="init-right">
                    <span class="init-progress-text">${init.completed_count}/${init.tactic_count}</span>
                    <div class="init-progress-bar">
                        <div class="init-progress-fill" style="width: ${init.progress}%"></div>
                    </div>
                </div>
            </div>
            <div class="init-body" id="body-${init.id}">
                <p class="init-desc">${init.description}</p>
                <div class="tactics-list">
                    ${init.tactics.length === 0
                        ? '<p class="empty-tactics">No tactics added yet</p>'
                        : init.tactics.map(t => renderTactic(t)).join("")}
                </div>
                <button class="add-tactic-btn" onclick="openAddTactic(${init.id})">
                    + Add Tactic
                </button>
            </div>
        </div>
    `;
}

function renderTactic(t) {
    const nameClass = t.status === "completed" ? "completed" : "";
    const dueDateStr = t.due_date ? `Due: ${new Date(t.due_date).toLocaleDateString("en-US", { month: "short", day: "numeric" })}` : "";
    return `
        <div class="tactic-item" data-tactic-id="${t.id}">
            <div class="tactic-status-dot ${t.status}" onclick="cycleStatus(${t.id}, '${t.status}')" title="Click to change status"></div>
            <div class="tactic-info">
                <div class="tactic-name ${nameClass}">${t.name}</div>
                <div class="tactic-meta">
                    <select class="tactic-status-select" onchange="updateStatus(${t.id}, this.value)">
                        <option value="not_started" ${t.status === "not_started" ? "selected" : ""}>Not Started</option>
                        <option value="in_progress" ${t.status === "in_progress" ? "selected" : ""}>In Progress</option>
                        <option value="completed" ${t.status === "completed" ? "selected" : ""}>Completed</option>
                        <option value="blocked" ${t.status === "blocked" ? "selected" : ""}>Blocked</option>
                    </select>
                    <span class="effort-badge ${t.effort}">Effort: ${t.effort}</span>
                    <span class="impact-badge ${t.impact}">Impact: ${t.impact}</span>
                    ${dueDateStr ? `<span>${dueDateStr}</span>` : ""}
                </div>
            </div>
            <div class="tactic-actions">
                <button onclick="openEditTactic(${t.id})">Edit</button>
                <button class="delete" onclick="deleteTactic(${t.id})">Delete</button>
            </div>
        </div>
    `;
}

function toggleInit(id) {
    const body = document.getElementById(`body-${id}`);
    const expand = document.getElementById(`expand-${id}`);
    body.classList.toggle("open");
    expand.classList.toggle("open");
}

// --- Status management ---

const statusOrder = ["not_started", "in_progress", "completed", "blocked"];

async function cycleStatus(tacticId, currentStatus) {
    const idx = statusOrder.indexOf(currentStatus);
    const next = statusOrder[(idx + 1) % statusOrder.length];
    await updateStatus(tacticId, next);
}

async function updateStatus(tacticId, newStatus) {
    await fetch(`/api/tactics/${tacticId}/status`, {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ status: newStatus })
    });
    fetchDashboard();
}

// --- Modal ---

function openAddTactic(initId) {
    document.getElementById("modalTitle").textContent = "Add Tactic";
    document.getElementById("tacticForm").reset();
    document.getElementById("tacticId").value = "";
    document.getElementById("initiativeId").value = initId;
    document.getElementById("modalOverlay").classList.add("open");
}

function openEditTactic(tacticId) {
    // Find the tactic in dashboard data
    let tactic = null;
    for (const phase of dashboardData.phases) {
        for (const init of phase.initiatives) {
            for (const t of init.tactics) {
                if (t.id === tacticId) { tactic = t; break; }
            }
        }
    }
    if (!tactic) return;

    document.getElementById("modalTitle").textContent = "Edit Tactic";
    document.getElementById("tacticId").value = tactic.id;
    document.getElementById("initiativeId").value = tactic.initiative_id;
    document.getElementById("tacticName").value = tactic.name;
    document.getElementById("tacticDesc").value = tactic.description || "";
    document.getElementById("tacticStatus").value = tactic.status;
    document.getElementById("tacticEffort").value = tactic.effort;
    document.getElementById("tacticImpact").value = tactic.impact;
    document.getElementById("tacticDue").value = tactic.due_date || "";
    document.getElementById("tacticNotes").value = tactic.notes || "";
    document.getElementById("modalOverlay").classList.add("open");
}

function closeModal() {
    document.getElementById("modalOverlay").classList.remove("open");
}

async function saveTactic(e) {
    e.preventDefault();
    const id = document.getElementById("tacticId").value;
    const data = {
        initiative_id: parseInt(document.getElementById("initiativeId").value),
        name: document.getElementById("tacticName").value,
        description: document.getElementById("tacticDesc").value,
        status: document.getElementById("tacticStatus").value,
        effort: document.getElementById("tacticEffort").value,
        impact: document.getElementById("tacticImpact").value,
        due_date: document.getElementById("tacticDue").value || null,
        notes: document.getElementById("tacticNotes").value,
    };

    if (id) {
        await fetch(`/api/tactics/${id}`, {
            method: "PUT",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(data)
        });
    } else {
        await fetch("/api/tactics", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(data)
        });
    }

    closeModal();
    fetchDashboard();
}

async function deleteTactic(tacticId) {
    if (!confirm("Delete this tactic?")) return;
    await fetch(`/api/tactics/${tacticId}`, { method: "DELETE" });
    fetchDashboard();
}

// Close modal on overlay click
document.getElementById("modalOverlay").addEventListener("click", (e) => {
    if (e.target === e.currentTarget) closeModal();
});

// Close modal on Escape
document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") closeModal();
});

// Init
fetchDashboard();
