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
    document.getElementById("totalActivities").textContent = stats.total_activities;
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
                    <span class="init-progress-text">${init.completed_count}/${init.activity_count}</span>
                    <div class="init-progress-bar">
                        <div class="init-progress-fill" style="width: ${init.progress}%"></div>
                    </div>
                </div>
            </div>
            <div class="init-body" id="body-${init.id}">
                <p class="init-desc">${init.description}</p>
                <div class="activities-list">
                    ${init.activities.length === 0
                        ? '<p class="empty-activities">No activities added yet</p>'
                        : init.activities.map(t => renderActivity(t)).join("")}
                </div>
                <button class="add-activity-btn" onclick="openAddActivity(${init.id})">
                    + Add Activity
                </button>
            </div>
        </div>
    `;
}

function renderActivity(t) {
    const nameClass = t.status === "completed" ? "completed" : "";
    const dueDateStr = t.due_date ? `Due: ${new Date(t.due_date).toLocaleDateString("en-US", { month: "short", day: "numeric" })}` : "";
    const completedStr = t.completed_at ? `Completed: ${new Date(t.completed_at).toLocaleDateString("en-US", { month: "short", day: "numeric" })}` : "";
    return `
        <div class="activity-item" data-activity-id="${t.id}">
            <div class="activity-status-dot ${t.status}" onclick="handleStatusClick(${t.id}, '${t.status}')" title="Click to change status"></div>
            <div class="activity-info">
                <div class="activity-name ${nameClass}">${t.name}</div>
                <div class="activity-meta">
                    <select class="activity-status-select" onchange="handleStatusChange(${t.id}, this.value)">
                        <option value="not_started" ${t.status === "not_started" ? "selected" : ""}>Not Started</option>
                        <option value="in_progress" ${t.status === "in_progress" ? "selected" : ""}>In Progress</option>
                        <option value="completed" ${t.status === "completed" ? "selected" : ""}>Completed</option>
                        <option value="blocked" ${t.status === "blocked" ? "selected" : ""}>Blocked</option>
                    </select>
                    <span class="effort-badge ${t.effort}">Effort: ${t.effort}</span>
                    <span class="impact-badge ${t.impact}">Impact: ${t.impact}</span>
                    ${dueDateStr ? `<span>${dueDateStr}</span>` : ""}
                    ${completedStr ? `<span class="completed-date">${completedStr}</span>` : ""}
                </div>
            </div>
            <div class="activity-actions">
                <button onclick="openEditActivity(${t.id})">Edit</button>
                <button class="delete" onclick="deleteActivity(${t.id})">Delete</button>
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

const statusOrder = ["not_started", "in_progress", "completed", "blocked"];

function handleStatusClick(activityId, currentStatus) {
    const idx = statusOrder.indexOf(currentStatus);
    const next = statusOrder[(idx + 1) % statusOrder.length];
    handleStatusChange(activityId, next);
}

function handleStatusChange(activityId, newStatus) {
    if (newStatus === "completed") {
        openCompletionModal(activityId);
    } else {
        updateStatus(activityId, newStatus);
    }
}

async function updateStatus(activityId, newStatus, completedAt) {
    const body = { status: newStatus };
    if (completedAt) body.completed_at = completedAt;
    await fetch(`/api/activities/${activityId}/status`, {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body)
    });
    fetchDashboard();
}

// --- Completion Modal ---

function openCompletionModal(activityId) {
    document.getElementById("completionActivityId").value = activityId;
    document.getElementById("completionDate").value = new Date().toISOString().split("T")[0];
    document.getElementById("completionModal").classList.add("open");
}

function closeCompletionModal() {
    document.getElementById("completionModal").classList.remove("open");
}

function confirmCompletion() {
    const activityId = parseInt(document.getElementById("completionActivityId").value);
    const completedAt = document.getElementById("completionDate").value;
    closeCompletionModal();
    updateStatus(activityId, "completed", completedAt);
}

// --- Add/Edit Modal ---

function openAddActivity(initId) {
    document.getElementById("modalTitle").textContent = "Add Activity";
    document.getElementById("activityForm").reset();
    document.getElementById("activityId").value = "";
    document.getElementById("initiativeId").value = initId;
    document.getElementById("completedAtGroup").style.display = "none";
    document.getElementById("modalOverlay").classList.add("open");
}

function openEditActivity(activityId) {
    let activity = null;
    for (const phase of dashboardData.phases) {
        for (const init of phase.initiatives) {
            for (const t of init.activities) {
                if (t.id === activityId) { activity = t; break; }
            }
        }
    }
    if (!activity) return;

    document.getElementById("modalTitle").textContent = "Edit Activity";
    document.getElementById("activityId").value = activity.id;
    document.getElementById("initiativeId").value = activity.initiative_id;
    document.getElementById("activityName").value = activity.name;
    document.getElementById("activityDesc").value = activity.description || "";
    document.getElementById("activityStatus").value = activity.status;
    document.getElementById("activityEffort").value = activity.effort;
    document.getElementById("activityImpact").value = activity.impact;
    document.getElementById("activityDue").value = activity.due_date || "";
    document.getElementById("activityNotes").value = activity.notes || "";

    const completedGroup = document.getElementById("completedAtGroup");
    const completedInput = document.getElementById("activityCompletedAt");
    if (activity.status === "completed") {
        completedGroup.style.display = "block";
        completedInput.value = activity.completed_at || "";
    } else {
        completedGroup.style.display = "none";
        completedInput.value = "";
    }

    document.getElementById("modalOverlay").classList.add("open");
}

function closeModal() {
    document.getElementById("modalOverlay").classList.remove("open");
}

// Show/hide completed_at field based on status selection
function onStatusChange() {
    const status = document.getElementById("activityStatus").value;
    const completedGroup = document.getElementById("completedAtGroup");
    const completedInput = document.getElementById("activityCompletedAt");
    if (status === "completed") {
        completedGroup.style.display = "block";
        if (!completedInput.value) {
            completedInput.value = new Date().toISOString().split("T")[0];
        }
    } else {
        completedGroup.style.display = "none";
    }
}

async function saveActivity(e) {
    e.preventDefault();
    const id = document.getElementById("activityId").value;
    const data = {
        initiative_id: parseInt(document.getElementById("initiativeId").value),
        name: document.getElementById("activityName").value,
        description: document.getElementById("activityDesc").value,
        status: document.getElementById("activityStatus").value,
        effort: document.getElementById("activityEffort").value,
        impact: document.getElementById("activityImpact").value,
        due_date: document.getElementById("activityDue").value || null,
        completed_at: document.getElementById("activityCompletedAt").value || null,
        notes: document.getElementById("activityNotes").value,
    };

    if (id) {
        await fetch(`/api/activities/${id}`, {
            method: "PUT",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(data)
        });
    } else {
        await fetch("/api/activities", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(data)
        });
    }

    closeModal();
    fetchDashboard();
}

async function deleteActivity(activityId) {
    if (!confirm("Delete this activity?")) return;
    await fetch(`/api/activities/${activityId}`, { method: "DELETE" });
    fetchDashboard();
}

document.getElementById("modalOverlay").addEventListener("click", (e) => {
    if (e.target === e.currentTarget) closeModal();
});
document.getElementById("completionModal").addEventListener("click", (e) => {
    if (e.target === e.currentTarget) closeCompletionModal();
});
document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") { closeModal(); closeCompletionModal(); }
});

fetchDashboard();
