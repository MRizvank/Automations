/* ═══════════════════════════════════════════════════
   RELAY AI v5.0 — ChatGPT-Style Dashboard Script
   ═══════════════════════════════════════════════════ */

// ─── STATE ───────────────────────────────────
let currentChatId = null;
let allChats = [];
let pollingTimer = null;
let lastMessageCount = 0;
let isWaitingForResponse = false;
let currentView = 'chat'; // 'chat' or 'system'
let lastLogsJson = '';

// ─── TOAST SYSTEM ────────────────────────────
const AppToast = {
    show(title, description, type = 'info', duration = 5000) {
        const container = document.getElementById('toast-container');
        if (!container) return;

        const toast = document.createElement('div');
        toast.className = `toast toast-${type}`;

        const icons = {
            success: `<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"/><polyline points="22 4 12 14.01 9 11.01"/></svg>`,
            error: `<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><circle cx="12" cy="12" r="10"/><line x1="15" y1="9" x2="9" y2="15"/><line x1="9" y1="9" x2="15" y2="15"/></svg>`,
            warning: `<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><path d="M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z"/><line x1="12" y1="9" x2="12" y2="13"/><line x1="12" y1="17" x2="12.01" y2="17"/></svg>`,
            info: `<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><circle cx="12" cy="12" r="10"/><line x1="12" y1="16" x2="12" y2="12"/><line x1="12" y1="8" x2="12.01" y2="8"/></svg>`
        };

        toast.innerHTML = `
            <div class="toast-icon-wrapper">${icons[type] || icons.info}</div>
            <div class="toast-content">
                <div class="toast-title">${title}</div>
                <div class="toast-desc">${description}</div>
            </div>
            <div class="toast-progress"></div>
        `;

        container.appendChild(toast);
        const progress = toast.querySelector('.toast-progress');
        progress.style.transition = `transform ${duration}ms linear`;
        progress.style.transform = 'scaleX(1)';
        setTimeout(() => progress.style.transform = 'scaleX(0)', 10);

        const timer = setTimeout(() => this.dismiss(toast), duration);
        toast.onclick = () => { clearTimeout(timer); this.dismiss(toast); };
    },
    dismiss(toast) {
        toast.classList.add('removing');
        setTimeout(() => toast.remove(), 350);
    }
};

const SystemBanner = {
    show(title, message, actionText = 'FIX', actionFn = null) {
        const banner = document.getElementById('system-alert-banner');
        if (!banner) return;
        banner.querySelector('h4').textContent = title;
        banner.querySelector('p').textContent = message;
        const btn = banner.querySelector('.banner-action');
        if (actionFn) { btn.style.display = 'block'; btn.textContent = actionText; btn.onclick = actionFn; }
        else { btn.style.display = 'none'; }
        banner.classList.add('active');
    },
    hide() {
        const banner = document.getElementById('system-alert-banner');
        if (banner) banner.classList.remove('active');
    }
};

function showToast(message, type = 'info') {
    const titles = { success: 'Success', error: 'Error', warning: 'Warning', info: 'Info' };
    AppToast.show(titles[type] || 'System', message, type);
}

// ─── CHAT MANAGEMENT ─────────────────────────
async function loadChatList() {
    try {
        const res = await fetch('/api/chats');
        const data = await res.json();
        allChats = data.chats || [];
        renderChatList(allChats);
    } catch (e) {
        console.error('Failed to load chats:', e);
    }
}

function renderChatList(chats) {
    const list = document.getElementById('chat-list');
    if (!list) return;

    if (chats.length === 0) {
        list.innerHTML = `
            <div style="padding: 24px; text-align: center; color: var(--text-dim); font-size: 0.75rem;">
                No conversations yet.<br>Start a new chat to begin.
            </div>
        `;
        return;
    }

    list.innerHTML = chats.map(chat => `
        <div class="chat-item ${chat.id === currentChatId ? 'active' : ''}" 
             onclick="openChat('${chat.id}')" data-id="${chat.id}">
            <div class="chat-item-icon">💬</div>
            <div class="chat-item-content">
                <div class="chat-item-title">${escapeHtml(chat.title)}</div>
                <div class="chat-item-preview">${escapeHtml(chat.preview)}</div>
                <div class="chat-item-meta">${chat.message_count} msgs • ${chat.last_modified}</div>
            </div>
            <button class="chat-item-delete" onclick="event.stopPropagation(); deleteChat('${chat.id}')" title="Delete">
                <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M3 6h18"/><path d="M19 6v14c0 1-1 2-2 2H7c-1 0-2-1-2-2V6"/><path d="M8 6V4c0-1 1-2 2-2h4c1 0 2 1 2 2v2"/></svg>
            </button>
        </div>
    `).join('');
}

function filterChats(q) {
    if (!q) {
        renderChatList(allChats);
        return;
    }
    const filtered = allChats.filter(c =>
        c.title.toLowerCase().includes(q.toLowerCase()) ||
        c.preview.toLowerCase().includes(q.toLowerCase())
    );
    renderChatList(filtered);
}

async function createNewChat() {
    try {
        const res = await fetch('/api/chat/new', { method: 'POST' });
        const data = await res.json();
        if (data.chat_id) {
            currentChatId = data.chat_id;
            await loadChatList();
            openChat(data.chat_id);
            showToast('New conversation created', 'success');
        }
    } catch (e) {
        showToast('Failed to create chat', 'error');
    }
}

async function openChat(chatId) {
    currentChatId = chatId;
    lastMessageCount = 0;

    // Update active state in sidebar
    document.querySelectorAll('.chat-item').forEach(el => {
        el.classList.toggle('active', el.dataset.id === chatId);
    });

    // Show chat view
    if (currentView !== 'chat') toggleView('chat');

    // Hide welcome, show loading
    const welcome = document.getElementById('welcome-screen');
    if (welcome) welcome.style.display = 'none';

    // Update header
    const chat = allChats.find(c => c.id === chatId);
    if (chat) {
        document.getElementById('chat-title').textContent = chat.title || 'Conversation';
        document.getElementById('chat-subtitle').textContent = `${chat.message_count} messages • ${chat.last_modified}`;
    }

    // Load messages
    await loadMessages(chatId);

    // Start polling for this chat
    startChatPolling();
}

async function loadMessages(chatId) {
    try {
        const res = await fetch(`/api/chat?id=${chatId}`);
        const data = await res.json();
        renderMessages(data.messages || []);
    } catch (e) {
        console.error('Failed to load messages:', e);
    }
}

function renderMessages(messages) {
    const container = document.getElementById('chat-messages');
    const welcome = document.getElementById('welcome-screen');

    if (messages.length === 0) {
        if (welcome) welcome.style.display = '';
        return;
    }

    if (welcome) welcome.style.display = 'none';

    // Only re-render if count changed
    if (messages.length === lastMessageCount) return;
    lastMessageCount = messages.length;

    let html = '';
    messages.forEach(msg => {
        const role = msg.role || 'assistant';
        const isUser = role === 'user';
        const avatar = isUser ? 'Y' : 'R';
        const sender = isUser ? 'You' : 'Relay AI';
        const timestamp = msg.timestamp ? new Date(msg.timestamp).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }) : '';

        html += `
            <div class="message ${role}">
                <div class="message-inner">
                    <div class="message-avatar">${avatar}</div>
                    <div class="message-body">
                        <div class="message-sender">${sender}</div>
                        <div class="message-content">${formatContent(msg.content || '')}</div>
                        ${timestamp ? `<div class="message-timestamp">${timestamp}</div>` : ''}
                    </div>
                </div>
            </div>
        `;
    });

    container.innerHTML = html;

    // Show typing indicator if waiting
    if (isWaitingForResponse) {
        container.innerHTML += `
            <div class="message assistant" id="typing-message">
                <div class="message-inner">
                    <div class="message-avatar">R</div>
                    <div class="message-body">
                        <div class="message-sender">Relay AI</div>
                        <div class="typing-indicator">
                            <div class="typing-dot"></div>
                            <div class="typing-dot"></div>
                            <div class="typing-dot"></div>
                        </div>
                    </div>
                </div>
            </div>
        `;
    }

    // Scroll to bottom
    container.scrollTop = container.scrollHeight;
}

function formatContent(text) {
    // Basic markdown-like formatting
    let formatted = escapeHtml(text);

    // Inline code
    formatted = formatted.replace(/`([^`]+)`/g, '<code>$1</code>');

    // Bold
    formatted = formatted.replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>');
    formatted = formatted.replace(/\*(.+?)\*/g, '<em>$1</em>');

    // Links
    formatted = formatted.replace(/\[([^\]]+)\]\(([^)]+)\)/g, '<a href="$2" target="_blank" style="color: var(--accent); text-decoration: underline;">$1</a>');

    // Download links [DOWNLOAD:path/to/file]
    formatted = formatted.replace(/\[DOWNLOAD:([^\]]+)\]/g, (match, path) => {
        const fileName = path.split(/[/\\]/).pop();
        return `<div class="download-box">
            <div class="download-icon">📄</div>
            <div class="download-info">
                <div class="download-name">${escapeHtml(fileName)}</div>
                <a href="/api/download?file=${encodeURIComponent(path)}" class="download-link" download>Download File</a>
            </div>
        </div>`;
    });

    return formatted;
}

async function sendMessage() {
    const input = document.getElementById('chat-input');
    const msg = input.value.trim();
    if (!msg) return;

    // Create new chat if none selected
    if (!currentChatId) {
        await createNewChat();
    }

    // Clear input
    input.value = '';
    input.style.height = 'auto';

    // Hide welcome
    const welcome = document.getElementById('welcome-screen');
    if (welcome) welcome.style.display = 'none';

    // Add user message immediately to UI
    const container = document.getElementById('chat-messages');
    const now = new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
    container.innerHTML += `
        <div class="message user">
            <div class="message-inner">
                <div class="message-avatar">Y</div>
                <div class="message-body">
                    <div class="message-sender">You</div>
                    <div class="message-content">${formatContent(msg)}</div>
                    <div class="message-timestamp">${now}</div>
                </div>
            </div>
        </div>
    `;

    // Show typing indicator
    isWaitingForResponse = true;
    container.innerHTML += `
        <div class="message assistant" id="typing-message">
            <div class="message-inner">
                <div class="message-avatar">R</div>
                <div class="message-body">
                    <div class="message-sender">Relay AI</div>
                    <div class="typing-indicator">
                        <div class="typing-dot"></div>
                        <div class="typing-dot"></div>
                        <div class="typing-dot"></div>
                    </div>
                </div>
            </div>
        </div>
    `;
    container.scrollTop = container.scrollHeight;

    // Send to API
    try {
        await fetch('/api/chat', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ chat_id: currentChatId, message: msg })
        });

        // Start aggressive polling for response
        startResponsePolling();
    } catch (e) {
        showToast('Failed to send message', 'error');
        isWaitingForResponse = false;
        const typing = document.getElementById('typing-message');
        if (typing) typing.remove();
    }
}

function quickSend(text) {
    document.getElementById('chat-input').value = text;
    sendMessage();
}

// ─── POLLING ─────────────────────────────────
function startChatPolling() {
    if (pollingTimer) clearInterval(pollingTimer);
    pollingTimer = setInterval(async () => {
        if (currentChatId && currentView === 'chat') {
            await loadMessages(currentChatId);
        }
    }, 5000); // Normal poll every 5s
}

function startResponsePolling() {
    // Poll more aggressively when waiting for response
    let attempts = 0;
    const maxAttempts = 60; // 60 * 2s = 2 min max wait

    const poll = setInterval(async () => {
        attempts++;
        if (!isWaitingForResponse || attempts > maxAttempts) {
            clearInterval(poll);
            isWaitingForResponse = false;
            const typing = document.getElementById('typing-message');
            if (typing) typing.remove();
            return;
        }

        try {
            const res = await fetch(`/api/chat?id=${currentChatId}`);
            const data = await res.json();
            const msgs = data.messages || [];

            // Check if we got a new message (assistant response)
            if (msgs.length > lastMessageCount) {
                const lastMsg = msgs[msgs.length - 1];
                if (lastMsg.role === 'assistant') {
                    isWaitingForResponse = false;
                    clearInterval(poll);
                    renderMessages(msgs);
                    loadChatList(); // Refresh sidebar
                }
            }
        } catch (e) {
            console.error('Polling error:', e);
        }
    }, 2000);
}

async function deleteChat(chatId) {
    if (!confirm('Delete this conversation?')) return;

    try {
        await fetch('/api/chat/delete', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ chat_id: chatId })
        });

        if (currentChatId === chatId) {
            currentChatId = null;
            lastMessageCount = 0;
            document.getElementById('chat-messages').innerHTML = '';
            const welcome = document.getElementById('welcome-screen');
            if (welcome) welcome.style.display = '';
            document.getElementById('chat-title').textContent = 'New Conversation';
            document.getElementById('chat-subtitle').textContent = 'Ask anything — research, code, analysis';
        }

        await loadChatList();
        showToast('Conversation deleted', 'success');
    } catch (e) {
        showToast('Failed to delete', 'error');
    }
}

// ─── VIEW TOGGLING ───────────────────────────
function toggleView(view) {
    currentView = view;
    const chatView = document.getElementById('chat-view');
    const sysView = document.getElementById('system-view');

    if (view === 'system') {
        chatView.style.display = 'none';
        sysView.classList.remove('hidden');
        sysView.style.display = '';
        updateSystemDashboard();
    } else {
        chatView.style.display = '';
        sysView.classList.add('hidden');
        sysView.style.display = 'none';
    }
}

function toggleSidebar() {
    document.getElementById('sidebar').classList.toggle('open');
}

// ─── INPUT HANDLING ──────────────────────────
function handleInputKey(e) {
    if (e.key === 'Enter' && !e.shiftKey) {
        e.preventDefault();
        sendMessage();
    }
}

function autoGrow(el) {
    el.style.height = 'auto';
    el.style.height = Math.min(el.scrollHeight, 150) + 'px';
}

// ─── SYSTEM DASHBOARD ────────────────────────
async function updateSystemDashboard() {
    try {
        const res = await fetch('/api/status');
        const data = await res.json();

        // Telemetry
        const el = (id) => document.getElementById(id);
        if (el('sys-health')) el('sys-health').textContent = `${data.metrics.score}%`;
        if (el('sys-cpu')) el('sys-cpu').textContent = `${data.metrics.cpu}%`;
        if (el('sys-ram')) el('sys-ram').textContent = `${data.metrics.ram}%`;
        if (el('sys-rag')) el('sys-rag').textContent = data.metrics.rag?.total_chunks || 0;
        if (el('sys-web')) el('sys-web').textContent = `${data.web_search_count || 0}/5`;

        // Health badge in chat header
        if (el('health-score')) {
            el('health-score').textContent = data.metrics.score || 100;
            const badge = el('health-badge');
            if (badge) {
                const color = data.metrics.score >= 80 ? 'var(--success)' :
                    data.metrics.score >= 50 ? 'var(--warning)' : 'var(--danger)';
                badge.style.color = color;
                badge.style.borderColor = color;
            }
        }

        // Agents
        for (const [agent, status] of Object.entries(data.agents || {})) {
            const agentEl = el(`status-${agent}`);
            if (agentEl) agentEl.textContent = status;
        }

        // Logs (only when viewing system)
        if (currentView === 'system') {
            const currentLogsJson = JSON.stringify(data.logs);
            if (currentLogsJson !== lastLogsJson) {
                const logContainer = el('log-content');
                if (logContainer && data.logs) {
                    logContainer.innerHTML = data.logs.map(log => `
                        <div class="log-entry">
                            <span class="log-time">[${log.time}]</span>
                            <span class="log-sender">${log.sender}:</span>
                            ${formatContent(log.content)}
                        </div>
                    `).join('');
                    logContainer.scrollTop = logContainer.scrollHeight;
                }
                lastLogsJson = currentLogsJson;
            }
        }

        // Sidebar status
        if (el('sidebar-status')) {
            el('sidebar-status').textContent = `System ${data.state || 'Online'}`;
        }

        // Banner alerts
        if (data.metrics.score < 60) {
            SystemBanner.show('SYSTEM HEALTH ALERT', `Health score: ${data.metrics.score}%`, 'RUN CLEANUP', () => controlSystem('terminate'));
        } else {
            SystemBanner.hide();
        }

    } catch (e) {
        console.error('System dashboard update failed:', e);
    }
}

// ─── CONTROLS ────────────────────────────────
async function controlSystem(action) {
    if (!confirm(`Are you sure you want to ${action}?`)) return;
    try {
        const res = await fetch('/api/control', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ action })
        });
        const data = await res.json();
        showToast(data.message || 'Command sent', 'success');
    } catch (e) {
        showToast('Command failed', 'error');
    }
}

// ─── MODEL MANAGEMENT ────────────────────────
async function loadModels() {
    try {
        const res = await fetch('/api/models');
        const data = await res.json();
        const select = document.getElementById('model-select');
        if (!select) return;

        select.innerHTML = '';
        if (!data.models || data.models.length === 0) {
            select.innerHTML = '<option value="">No models</option>';
            return;
        }

        data.models.forEach(m => {
            const opt = document.createElement('option');
            opt.value = m.name;
            opt.textContent = `${m.name} (${m.size_mb}MB)`;
            if (m.name === data.active_model) opt.selected = true;
            select.appendChild(opt);
        });
    } catch (e) {
        console.error('Failed to load models:', e);
    }
}

async function switchModel(name) {
    if (!name) return;
    try {
        await fetch('/api/models', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ model: name })
        });
        showToast(`Model: ${name}`, 'info');
    } catch (e) {
        showToast('Failed to switch model', 'error');
    }
}

// ─── UTILITIES ───────────────────────────────
function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

// ─── INITIALIZATION ──────────────────────────
document.addEventListener('DOMContentLoaded', () => {
    loadChatList();
    loadModels();
    updateSystemDashboard();

    // Poll system status every 8s (lighter than before)
    setInterval(updateSystemDashboard, 8000);
    // Refresh chat list every 15s
    setInterval(loadChatList, 15000);
});
