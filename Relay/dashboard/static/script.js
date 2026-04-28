// ─── Toast Notification System ──────────────────────────────
const AppToast = {
    show: function (title, description, type = 'info', duration = 5000) {
        const container = document.getElementById('toast-container');
        if (!container) return;

        const toast = document.createElement('div');
        toast.className = `toast toast-${type}`;

        const icons = { success: '✓', error: '✕', warning: '⚠', info: 'ℹ' };

        toast.innerHTML = `
            <div class="toast-icon">${icons[type] || 'ℹ'}</div>
            <div class="toast-content">
                <div class="toast-title">${title}</div>
                <div class="toast-desc">${description}</div>
            </div>
            <div class="toast-progress"></div>
        `;

        container.appendChild(toast);

        const progress = toast.querySelector('.toast-progress');
        progress.style.transition = `width ${duration}ms linear`;
        setTimeout(() => progress.style.width = '0%', 10);

        const timer = setTimeout(() => this.dismiss(toast), duration);
        toast.onclick = () => { clearTimeout(timer); this.dismiss(toast); };
    },

    dismiss: function (toast) {
        toast.classList.add('removing');
        setTimeout(() => toast.remove(), 400);
    }
};

// ─── System Banner Manager ────────────────────────────────────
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
    AppToast.show(type.toUpperCase(), message, type);
}

// ─── Sender color mapping ─────────────────────────────────────
const SENDER_COLORS = {
    'AI':          '#818cf8',   // indigo — Relay AI
    'System':      '#94a3b8',   // slate
    'Error':       '#f87171',   // red
    'You':         '#7aa2f7',   // blue
    'Orchestrator':'#e2b714',   // amber
    'Researcher':  '#34d399',   // emerald
    'Developer':   '#60a5fa',   // light blue
    'Critic':      '#c084fc',   // purple
    'WebUI':       '#818cf8',   // indigo
};

function getSenderColor(sender) {
    for (const [key, color] of Object.entries(SENDER_COLORS)) {
        if (sender.toLowerCase().includes(key.toLowerCase())) return color;
    }
    return '#94a3b8';
}

// ─── Content Formatter ───────────────────────────────────────
function formatContent(text) {
    if (!text) return '';

    // Escape HTML first to prevent XSS
    let escaped = text
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;');

    // Fenced code blocks (``` ... ```)
    escaped = escaped.replace(/```(\w*)\n?([\s\S]*?)```/g, (_, lang, code) => {
        return `<pre class="log-code-block"><code>${code.trim()}</code></pre>`;
    });

    // Inline code
    escaped = escaped.replace(/`([^`]+)`/g, '<code class="log-inline-code">$1</code>');

    // Bold
    escaped = escaped.replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>');

    // Italic
    escaped = escaped.replace(/\*(.+?)\*/g, '<em style="color:#c0caf5;">$1</em>');

    // Markdown links
    escaped = escaped.replace(/\[([^\]]+)\]\(([^)]+)\)/g,
        '<a href="$2" target="_blank" style="color:var(--primary);text-decoration:underline;">$1</a>');

    // Download links [DOWNLOAD:path]
    escaped = escaped.replace(/\[DOWNLOAD:([^\]]+)\]/g, (match, path) => {
        const fileName = path.split(/[/\\]/).pop();
        return `<div class="log-download-box">
            <span class="download-icon">📄</span>
            <div class="download-info">
                <div class="download-name">${fileName}</div>
                <a href="/api/download?file=${encodeURIComponent(path)}" class="download-link" download>Download</a>
            </div>
        </div>`;
    });

    // Newlines → <br> (only outside pre blocks)
    escaped = escaped.replace(/\n(?!<\/code>)/g, '<br>');

    return escaped;
}

// ─── Dashboard State ──────────────────────────────────────────
let lastLogsJson = '';
let isInspecting = false;
let cmdHistory = [];
let cmdHistoryIdx = -1;

// ─── Dashboard Update ─────────────────────────────────────────
async function updateDashboard() {
    try {
        const response = await fetch('/api/status');
        const data = await response.json();

        // Update Agent Cards
        for (const [agent, status] of Object.entries(data.agents)) {
            const el = document.getElementById(`status-${agent}`);
            if (!el) continue;

            const isThinking = status.toLowerCase().includes('think');
            const isError    = status.toLowerCase().includes('error') || status.toLowerCase().includes('fail');
            const isActive   = !['idle', 'initialising...'].includes(status.toLowerCase());

            const prevStatus = el.dataset.last;
            if (prevStatus !== status) {
                el.style.transition = 'color 0.3s';
                el.style.color = isThinking ? '#e2b714' : isError ? '#f87171' : isActive ? '#34d399' : '';
                el.dataset.last = status;
            }
            el.innerText = status;
        }

        // Update Logs (only when not inspecting a session)
        if (!isInspecting) {
            const currentLogsJson = JSON.stringify(data.logs);
            const logContainer = document.getElementById('log-content');

            if (data.logs && data.logs.length > 0 && currentLogsJson !== lastLogsJson) {
                // Render new entries incrementally instead of rebuilding all
                const existingCount = logContainer.querySelectorAll('.log-entry').length;
                const newEntries = data.logs.slice(existingCount);

                if (existingCount === 0 || newEntries.length > 5) {
                    // Full re-render for big diff or first load
                    logContainer.innerHTML = '';
                    data.logs.forEach(log => logContainer.appendChild(buildLogEntry(log)));
                } else {
                    newEntries.forEach(log => logContainer.appendChild(buildLogEntry(log)));
                }
                logContainer.scrollTop = logContainer.scrollHeight;
                lastLogsJson = currentLogsJson;
            }

            const analysisEl = document.getElementById('analysis-report');
            if (analysisEl) analysisEl.innerHTML = formatContent(data.analysis || 'No reports yet.');
        }

        // Session history
        renderSessionHistory(data.session_history || [], data.current_session);

        // Metrics
        updateMetrics(data.metrics);

        // System state badge
        updateStateBadge(data.state, data.metrics);

        // Reliability banner
        if (data.metrics.score < 60) {
            SystemBanner.show(
                'SYSTEM HEALTH ALERT',
                `Critical performance dip detected (${data.metrics.score}%). Recommend deep cleanup.`,
                'TERMINATE NOW',
                () => controlSystem('terminate')
            );
        } else if (data.metrics.tier === 'critical') {
            SystemBanner.show('CRITICAL STATE', 'Resource exhaustion imminent. All operations restricted.', 'RESTART', () => window.location.reload());
        } else {
            SystemBanner.hide();
        }

        document.getElementById('last-update').innerText = `Update: ${new Date().toLocaleTimeString()}`;

    } catch (error) {
        console.warn('Dashboard update failed:', error);
    }
}

function buildLogEntry(log) {
    const entry = document.createElement('div');
    entry.className = 'log-entry';
    const color = getSenderColor(log.sender);
    entry.innerHTML = `
        <span class="log-time">[${log.time || '--:--:--'}]</span>
        <span class="log-sender" style="color:${color}">${log.sender}:</span>
        <span class="log-msg">${formatContent(log.content)}</span>
    `;
    return entry;
}

function updateMetrics(metrics) {
    const cpu = metrics.cpu || 0;
    const ram = metrics.ram || 0;

    document.getElementById('cpu-val').innerText = `${cpu}%`;
    const cpuFill = document.getElementById('cpu-fill');
    cpuFill.style.width = `${cpu}%`;
    cpuFill.style.background = cpu > 85 ? '#f87171' : cpu > 60 ? '#fbbf24' : 'var(--primary)';

    document.getElementById('ram-val').innerText = `${ram}%`;
    const ramFill = document.getElementById('ram-fill');
    ramFill.style.width = `${ram}%`;
    ramFill.style.background = ram > 85 ? '#f87171' : ram > 60 ? '#fbbf24' : 'var(--secondary)';

    document.getElementById('sessions-val').innerText =
        metrics.sessions_count != null ? metrics.sessions_count : (metrics.sessions || 0);
    document.getElementById('active-session-id').innerText =
        document.querySelector('#active-session-id')?.dataset?.sid || 'None Running';
}

function updateStateBadge(state, metrics) {
    const stateBadge = document.querySelector('.status-badge span');
    const pulse = document.querySelector('.pulse');
    if (!stateBadge || !pulse) return;

    stateBadge.innerText = `SYSTEM ${state.toUpperCase()}`;
    const tierColors = { optimal: '#10b981', moderate: '#f59e0b', degraded: '#ef4444', critical: '#ff0000' };
    const color = tierColors[metrics.tier] || '#10b981';
    pulse.style.background = color;
    stateBadge.parentElement.style.color = color;
    stateBadge.parentElement.style.borderColor = color + '4d';
    stateBadge.parentElement.style.background = color + '26';

    let scoreEl = document.getElementById('health-score');
    if (!scoreEl) {
        scoreEl = document.createElement('span');
        scoreEl.id = 'health-score';
        scoreEl.style.cssText = 'margin-left:0.5rem;font-weight:800;opacity:0.8;';
        stateBadge.parentElement.appendChild(scoreEl);
    }
    scoreEl.innerText = `[${metrics.score}%]`;
}

function renderSessionHistory(sessions, currentSessionId) {
    const container = document.getElementById('session-history');
    if (!container) return;

    const currentHTML = container.innerHTML;
    container.innerHTML = '';

    sessions.forEach(s => {
        const item = document.createElement('div');
        item.className = 'session-item';
        item.style.cssText = `
            font-size:0.65rem;padding:6px 8px;border-radius:6px;
            background:${s.is_active ? 'rgba(129,140,248,0.2)' : 'rgba(255,255,255,0.03)'};
            color:${s.is_active ? 'var(--primary)' : '#94a3b8'};
            border:1px solid ${s.is_active ? 'var(--primary)' : 'rgba(255,255,255,0.05)'};
            display:flex;justify-content:space-between;align-items:center;
            cursor:pointer;transition:all 0.2s;margin-bottom:4px;
        `;
        item.onclick = (e) => { if (e.target.tagName !== 'BUTTON') viewSessionDetails(s.id); };

        const statusLabel = s.is_active
            ? '<span style="color:var(--secondary);font-weight:bold;">● LIVE</span>'
            : 'Archive';

        item.innerHTML = `
            <div style="display:flex;flex-direction:column;">
                <span style="font-weight:600;">${s.id}</span>
                <span style="font-size:0.55rem;opacity:0.7;">${statusLabel}</span>
            </div>
            <div style="display:flex;gap:4px;">
                ${s.is_active
                    ? `<button onclick="controlSystem('stop','${s.id}')" title="Stop" style="background:none;border:none;color:#ef4444;font-size:0.8rem;cursor:pointer;">⏹</button>`
                    : `<button onclick="deleteSession('${s.id}')" title="Delete" style="background:none;border:none;color:#94a3b8;font-size:0.8rem;cursor:pointer;opacity:0.5;">🗑</button>`
                }
            </div>
        `;
        container.appendChild(item);
    });

    // Keep active-session-id display updated
    const activeEl = document.getElementById('active-session-id');
    if (activeEl) activeEl.innerText = currentSessionId || 'None Running';
}

// ─── Session Details Viewer ───────────────────────────────────
async function viewSessionDetails(sessionId) {
    isInspecting = true;
    document.getElementById('btn-back-live').style.display = 'block';

    try {
        const response = await fetch(`/api/session_details?id=${sessionId}`);
        const data = await response.json();

        if (data.status === 'error') { showToast(data.message, 'error'); return; }

        const logContainer = document.getElementById('log-content');
        logContainer.innerHTML = `<div style="color:var(--primary);padding:5px;border-bottom:1px solid var(--glass-border);margin-bottom:15px;font-weight:800;display:flex;justify-content:space-between;">
            <span>MISSION LOG: ${sessionId}</span>
            <span style="font-size:0.6rem;color:var(--text-dim);">INSPECTION MODE</span>
        </div>`;

        data.forEach(entry => {
            const row = document.createElement('div');
            row.className = 'log-entry';
            const color = getSenderColor(entry.sender);
            row.innerHTML = `
                <span class="log-time" style="color:#565f89;">[${entry.readable_time || entry.timestamp || '??'}]</span>
                <span class="log-sender" style="color:${color};">${entry.sender}:</span>
                <div class="log-msg" style="white-space:pre-wrap;margin-left:20px;font-size:0.8rem;color:#c0caf5;">${formatContent(entry.content)}</div>
            `;
            logContainer.appendChild(row);
        });

        logContainer.scrollTop = 0;
        showToast(`Inspecting mission: ${sessionId}`, 'info');
    } catch (error) {
        showToast('Failed to fetch session details.', 'error');
    }
}

function exitInspection() {
    isInspecting = false;
    lastLogsJson = '';
    document.getElementById('btn-back-live').style.display = 'none';
    updateDashboard();
    showToast('Back to Live Stream', 'success');
}

async function deleteSession(sessionId) {
    if (!confirm(`Permanently delete mission log ${sessionId}?`)) return;
    try {
        const res = await fetch('/api/control', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ action: 'delete', session_id: sessionId })
        });
        const result = await res.json();
        showToast(result.message, 'success');
        setTimeout(updateDashboard, 500);
    } catch { showToast('Delete failed.', 'error'); }
}

// ─── Control System ───────────────────────────────────────────
async function controlSystem(action, sessionId = null) {
    if (!confirm(`Are you sure you want to ${action} the system?`)) return;
    try {
        const res = await fetch('/api/control', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ action, session_id: sessionId })
        });
        const result = await res.json();
        showToast(result.message, 'success');
    } catch { showToast('Control command failed.', 'error'); }
}

// ─── Send Command ─────────────────────────────────────────────
async function sendCommand() {
    const input = document.getElementById('cmd-input');
    const cmd = input.value.trim();
    if (!cmd) return;

    // Save to command history
    cmdHistory.unshift(cmd);
    if (cmdHistory.length > 50) cmdHistory.pop();
    cmdHistoryIdx = -1;

    // Show command locally
    const logContainer = document.getElementById('log-content');
    const entry = document.createElement('div');
    entry.className = 'log-entry';
    entry.innerHTML = `
        <span class="log-time">[${new Date().toLocaleTimeString()}]</span>
        <span class="log-sender" style="color:#7aa2f7;">You:</span>
        <span class="log-msg">${formatContent(cmd)}</span>
    `;
    logContainer.appendChild(entry);
    logContainer.scrollTop = logContainer.scrollHeight;

    // Add thinking indicator
    const thinkEl = document.createElement('div');
    thinkEl.id = 'thinking-indicator';
    thinkEl.className = 'log-entry';
    thinkEl.innerHTML = `
        <span class="log-time">[--:--:--]</span>
        <span class="log-sender" style="color:var(--primary);">AI:</span>
        <span class="log-msg" style="color:#565f89;font-style:italic;">Processing<span class="thinking-dots">...</span></span>
    `;
    logContainer.appendChild(thinkEl);
    logContainer.scrollTop = logContainer.scrollHeight;

    input.value = '';

    try {
        const response = await fetch('/api/command', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ command: cmd })
        });
        const result = await response.json();
        showToast(`✓ ${result.message}`, 'success');
    } catch {
        showToast('Failed to send command.', 'error');
    } finally {
        // Remove thinking indicator after a short delay (response appears via log poll)
        setTimeout(() => { document.getElementById('thinking-indicator')?.remove(); }, 3500);
    }
}

// ─── Model Management ─────────────────────────────────────────
async function loadModels() {
    try {
        const response = await fetch('/api/models');
        const data = await response.json();
        const select = document.getElementById('model-select');
        select.innerHTML = '';

        if (!data.models || data.models.length === 0) {
            select.innerHTML = '<option value="">No models found — is Ollama running?</option>';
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
        console.error('Failed to load models:', error);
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
        showToast(`Model switched → ${modelName}`, 'success');
        document.getElementById('ctx-limit').innerText = `ctx: ${result.context_limit}`;
    } catch { showToast('Failed to switch model.', 'error'); }
}

// ─── Event Listeners ──────────────────────────────────────────
document.addEventListener('DOMContentLoaded', () => {
    const cmdInput = document.getElementById('cmd-input');

    cmdInput.addEventListener('keydown', function (e) {
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault();
            sendCommand();
        }
        // Command history navigation
        if (e.key === 'ArrowUp') {
            e.preventDefault();
            if (cmdHistoryIdx < cmdHistory.length - 1) {
                cmdHistoryIdx++;
                this.value = cmdHistory[cmdHistoryIdx] || '';
            }
        }
        if (e.key === 'ArrowDown') {
            e.preventDefault();
            if (cmdHistoryIdx > 0) {
                cmdHistoryIdx--;
                this.value = cmdHistory[cmdHistoryIdx] || '';
            } else {
                cmdHistoryIdx = -1;
                this.value = '';
            }
        }
    });

    document.getElementById('model-select').addEventListener('change', function () {
        switchModel(this.value);
    });

    loadModels();
    updateDashboard();
});

// Polling — 3s live updates
setInterval(updateDashboard, 3000);
