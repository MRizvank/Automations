// ─── Shadcn-Inspired Notification System (v3.2.7) ──────────
const AppToast = {
    show: function (title, description, type = 'info', duration = 5000) {
        const container = document.getElementById('toast-container');
        if (!container) return;

        const toast = document.createElement('div');
        toast.className = `toast toast-${type}`;

        const icons = {
            success: '✓',
            error: '✕',
            warning: '⚠',
            info: 'ℹ'
        };

        toast.innerHTML = `
            <div class="toast-icon">${icons[type] || 'ℹ'}</div>
            <div class="toast-content">
                <div class="toast-title">${title}</div>
                <div class="toast-desc">${description}</div>
            </div>
            <div class="toast-progress"></div>
        `;

        container.appendChild(toast);

        // Progress bar animation
        const progress = toast.querySelector('.toast-progress');
        progress.style.transition = `width ${duration}ms linear`;
        setTimeout(() => progress.style.width = '0%', 10);

        // Auto remove
        const timer = setTimeout(() => {
            this.dismiss(toast);
        }, duration);

        toast.onclick = () => {
            clearTimeout(timer);
            this.dismiss(toast);
        };
    },

    dismiss: function (toast) {
        toast.classList.add('removing');
        setTimeout(() => toast.remove(), 400);
    }
};

// ─── System Banner Manager ──────────────────
const SystemBanner = {
    show: function (title, message, actionText = 'CLEANUP', actionFn = null) {
        const banner = document.getElementById('system-alert-banner');
        if (!banner) return;

        banner.querySelector('h4').textContent = title;
        banner.querySelector('p').textContent = message;

        const btn = banner.querySelector('.banner-action');
        if (actionFn) {
            btn.style.display = 'block';
            btn.textContent = actionText;
            btn.onclick = actionFn;
        } else {
            btn.style.display = 'none';
        }

        banner.classList.add('active');
    },

    hide: function () {
        const banner = document.getElementById('system-alert-banner');
        if (banner) banner.classList.remove('active');
    }
};

function showToast(message, type = 'info') {
    // Legacy support bridge
    AppToast.show(type.toUpperCase(), message, type);
}

// ─── Dashboard Update ────────────────────────
let lastLogsJson = "";
let isInspecting = false;

async function updateDashboard() {
    try {
        const response = await fetch('/api/status');
        const data = await response.json();

        // Update Agents
        for (const [agent, status] of Object.entries(data.agents)) {
            const el = document.getElementById(`status-${agent}`);
            if (el) {
                el.innerText = status;
                if (el.dataset.last !== status) {
                    el.style.color = '#fff';
                    setTimeout(() => el.style.color = '', 500);
                }
                el.dataset.last = status;
            }
        }

        // Only update logs if NOT in inspection mode
        if (!isInspecting) {
            const currentLogsJson = JSON.stringify(data.logs);
            const logContainer = document.getElementById('log-content');

            if (data.logs && data.logs.length > 0 && currentLogsJson !== lastLogsJson) {
                logContainer.innerHTML = '';
                data.logs.forEach(log => {
                    const entry = document.createElement('div');
                    entry.className = 'log-entry';
                    entry.innerHTML = `
                        <span class="log-time">[${log.time}]</span>
                        <span class="log-sender">${log.sender}:</span>
                        ${log.content}
                    `;
                    logContainer.appendChild(entry);
                });
                logContainer.scrollTop = logContainer.scrollHeight;
                lastLogsJson = currentLogsJson;
            }

            // Update Analysis only when live
            document.getElementById('analysis-report').innerText = data.analysis || 'No reports yet.';
        }

        // Render Session History
        const historyContainer = document.getElementById('session-history');
        if (data.session_history && historyContainer) {
            historyContainer.innerHTML = '';
            data.session_history.forEach(s => {
                const item = document.createElement('div');
                item.className = 'session-item';
                item.style.cssText = `
                    font-size: 0.65rem;
                    padding: 6px 8px;
                    border-radius: 6px;
                    background: ${s.is_active ? 'rgba(129, 140, 248, 0.2)' : 'rgba(255,255,255,0.03)'};
                    color: ${s.is_active ? 'var(--primary)' : '#94a3b8'};
                    border: 1px solid ${s.is_active ? 'var(--primary)' : 'rgba(255,255,255,0.05)'};
                    display: flex;
                    justify-content: space-between;
                    align-items: center;
                    cursor: pointer;
                    transition: all 0.2s;
                    margin-bottom: 4px;
                `;
                item.onclick = (e) => {
                    if (e.target.tagName !== 'BUTTON') viewSessionDetails(s.id);
                };

                const statusLabel = s.is_active ? '<span style="color: var(--secondary); font-weight: bold;">● LIVE</span>' : 'Archive';

                item.innerHTML = `
                    <div style="display: flex; flex-direction: column;">
                        <span style="font-weight: 600;">${s.id}</span>
                        <span style="font-size: 0.55rem; opacity: 0.7;">${statusLabel}</span>
                    </div>
                    <div style="display: flex; gap: 4px;">
                        ${s.is_active ?
                        `<button onclick="controlSystem('stop', '${s.id}')" title="Stop mission" style="background: none; border: none; color: #ef4444; font-size: 0.8rem; cursor: pointer;">⏹</button>` :
                        `<button onclick="deleteSession('${s.id}')" title="Delete log" style="background: none; border: none; color: #94a3b8; font-size: 0.8rem; cursor: pointer; opacity: 0.5;">🗑</button>`
                    }
                    </div>
                `;
                historyContainer.appendChild(item);
            });
        }

        // Update Metrics
        document.getElementById('cpu-val').innerText = `${data.metrics.cpu}%`;
        document.getElementById('cpu-fill').style.width = `${data.metrics.cpu}%`;
        document.getElementById('ram-val').innerText = `${data.metrics.ram}%`;
        document.getElementById('ram-fill').style.width = `${data.metrics.ram}%`;
        document.getElementById('sessions-val').innerText = data.metrics.sessions_count || data.metrics.sessions;
        document.getElementById('active-session-id').innerText = data.current_session || 'None Running';

        // Update System State Badge
        const stateBadge = document.querySelector('.status-badge span');
        const pulse = document.querySelector('.pulse');
        const stateText = data.state.toUpperCase();
        stateBadge.innerText = `SYSTEM ${stateText}`;

        const tierColors = { 'optimal': '#10b981', 'moderate': '#f59e0b', 'degraded': '#ef4444', 'critical': '#ff0000' };
        const color = tierColors[data.metrics.tier] || '#10b981';
        pulse.style.background = color;
        stateBadge.parentElement.style.color = color;
        stateBadge.parentElement.style.borderColor = color + '4d';
        stateBadge.parentElement.style.background = color + '26';

        if (!document.getElementById('health-score')) {
            const scoreSpan = document.createElement('span');
            scoreSpan.id = 'health-score';
            scoreSpan.style.cssText = 'margin-left: 0.5rem; font-weight: 800; opacity: 0.8;';
            stateBadge.parentElement.appendChild(scoreSpan);
        }
        document.getElementById('health-score').innerText = `[${data.metrics.score}%]`;
        document.getElementById('last-update').innerText = `Update: ${new Date().toLocaleTimeString()}`;

        // 🛡️ Reliability Governor Logic
        if (data.metrics.score < 60) {
            SystemBanner.show(
                'SYSTEM HEALTH ALERT',
                `Critical performance dip detected (${data.metrics.score}%). Recommend deep cleanup.`,
                'RUN SYSTEM CLEAN',
                () => controlSystem('terminate') // Fixed to call cleanup action
            );
        } else if (data.metrics.tier === 'critical') {
            SystemBanner.show('CRITICAL STATE', 'Resource exhaustion imminent. All operations restricted.', 'RESTART', () => window.location.reload());
        } else {
            SystemBanner.hide();
        }

    } catch (error) {
        console.error("Dashboard update failed:", error);
    }
}

// ─── Session Details Viewer ──────────────────
async function viewSessionDetails(sessionId) {
    isInspecting = true;
    document.getElementById('btn-back-live').style.display = 'block';

    try {
        const response = await fetch(`/api/session_details?id=${sessionId}`);
        const data = await response.json();

        if (data.status === 'error') {
            showToast(data.message, 'error');
            return;
        }

        const logContainer = document.getElementById('log-content');
        logContainer.innerHTML = `<div style="color: var(--primary); padding: 5px; border-bottom: 1px solid var(--glass-border); margin-bottom: 15px; font-weight: 800; display: flex; justify-content: space-between;">
            <span>MISSION LOG: ${sessionId}</span>
            <span style="font-size: 0.6rem; color: var(--text-dim);">INSPECTION MODE</span>
        </div>`;

        data.forEach(entry => {
            const row = document.createElement('div');
            row.className = 'log-entry';
            row.innerHTML = `
                <span class="log-time" style="color: #565f89;">[${entry.timestamp || '??'}]</span>
                <span class="log-sender" style="color: #7aa2f7;">${entry.sender}:</span>
                <div style="white-space: pre-wrap; margin-left: 20px; font-size: 0.8rem; color: #c0caf5;">${entry.content}</div>
            `;
            logContainer.appendChild(row);
        });

        logContainer.scrollTop = 0;
        showToast(`Inspecting mission: ${sessionId}`, 'info');

    } catch (error) {
        showToast("Failed to fetch session details.", 'error');
    }
}

function exitInspection() {
    isInspecting = false;
    lastLogsJson = ""; // Force reload of live logs
    document.getElementById('btn-back-live').style.display = 'none';
    updateDashboard(); // Immediate refresh to live state
    showToast("Back to Live Stream", 'success');
}

async function deleteSession(sessionId) {
    if (!confirm(`Permanently delete mission log ${sessionId}?`)) return;

    try {
        const response = await fetch('/api/control', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ action: 'delete', session_id: sessionId })
        });
        const result = await response.json();
        showToast(result.message, 'success');

        // Force immediate update to reflect the deletion
        setTimeout(updateDashboard, 500);
    } catch (error) {
        showToast("Delete failed.", 'error');
    }
}

// ─── Control System ──────────────────────────
async function controlSystem(action, sessionId = null) {
    if (!confirm(`Are you sure you want to ${action} the system?`)) return;

    try {
        const response = await fetch('/api/control', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ action, session_id: sessionId })
        });
        const result = await response.json();
        showToast(result.message, 'success');
    } catch (error) {
        showToast("Control command failed.", 'error');
    }
}

// ─── Send Command ────────────────────────────
async function sendCommand() {
    const input = document.getElementById('cmd-input');
    const cmd = input.value.trim();
    if (!cmd) return;

    // Show command locally in log
    const logContainer = document.getElementById('log-content');
    const entry = document.createElement('div');
    entry.className = 'log-entry';
    entry.innerHTML = `
        <span class="log-time">[${new Date().toLocaleTimeString()}]</span>
        <span class="log-sender" style="color: #7aa2f7;">You:</span>
        ${cmd}
    `;
    logContainer.appendChild(entry);
    logContainer.scrollTop = logContainer.scrollHeight;

    try {
        const response = await fetch('/api/command', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ command: cmd })
        });
        const result = await response.json();
        input.value = '';
        showToast(`✓ ${result.message}`, 'success');
    } catch (error) {
        showToast("Failed to send command.", 'error');
    }
}

// ─── Model Management ────────────────────────
async function loadModels() {
    try {
        const response = await fetch('/api/models');
        const data = await response.json();
        const select = document.getElementById('model-select');
        select.innerHTML = '';

        if (data.models.length === 0) {
            select.innerHTML = '<option value="">No models found</option>';
            return;
        }

        data.models.forEach(m => {
            const opt = document.createElement('option');
            opt.value = m.name;
            opt.textContent = `${m.name} (${m.size_mb}MB | ctx:${m.context_limit})`;
            if (m.name === data.active_model) {
                opt.selected = true;
                document.getElementById('ctx-limit').innerText = `ctx: ${m.context_limit}`;
            }
            select.appendChild(opt);
        });
    } catch (error) {
        console.error("Failed to load models:", error);
    }
}

async function switchModel(modelName) {
    if (!modelName) return;

    try {
        const response = await fetch('/api/models', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ model: modelName })
        });
        const result = await response.json();
        showToast(`Model: ${modelName}`, 'info');
        document.getElementById('ctx-limit').innerText = `ctx: ${result.context_limit}`;
    } catch (error) {
        showToast("Failed to switch model.", 'error');
    }
}

// ─── Event Listeners ─────────────────────────
document.addEventListener('DOMContentLoaded', () => {
    // Enter key for command input
    document.getElementById('cmd-input').addEventListener('keypress', function (e) {
        if (e.key === 'Enter') {
            sendCommand();
        }
    });

    // Model select change
    document.getElementById('model-select').addEventListener('change', function () {
        switchModel(this.value);
    });

    // Initial load
    loadModels();
    updateDashboard();
});

// Polling
setInterval(updateDashboard, 3000);
