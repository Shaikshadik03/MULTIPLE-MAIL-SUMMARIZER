// InboxAI Executive Assistant Dashboard - Frontend State & Controller
const API_BASE = '/api/v1';

let state = {
  inboxes: [],
  latestBriefing: null,
  profile: null,
};

// DOM Elements
const inboxesGrid = document.getElementById('inboxesGrid');
const briefingContainer = document.getElementById('briefingContainer');
const metricInboxesCount = document.getElementById('metricInboxesCount');
const metricInboxesBadge = document.getElementById('metricInboxesBadge');
const metricActionsCount = document.getElementById('metricActionsCount');
const metricOppsCount = document.getElementById('metricOppsCount');
const metricLastSync = document.getElementById('metricLastSync');

// Modals
const addInboxModal = document.getElementById('addInboxModal');
const settingsModal = document.getElementById('settingsModal');
const loadingModal = document.getElementById('loadingModal');

// Init
document.addEventListener('DOMContentLoaded', () => {
  initEventListeners();
  loadAllData();
});

function initEventListeners() {
  // Add Inbox Modal
  document.getElementById('btnOpenAddInbox').addEventListener('click', () => openModal(addInboxModal));
  document.getElementById('btnCloseAddInboxModal').addEventListener('click', () => closeModal(addInboxModal));
  document.getElementById('btnCancelAddInbox').addEventListener('click', () => closeModal(addInboxModal));
  document.getElementById('addInboxForm').addEventListener('submit', handleAddInbox);

  // Settings Modal
  document.getElementById('btnSettings').addEventListener('click', () => {
    populateSettingsForm();
    openModal(settingsModal);
  });
  document.getElementById('btnCloseSettingsModal').addEventListener('click', () => closeModal(settingsModal));
  document.getElementById('btnCancelSettings').addEventListener('click', () => closeModal(settingsModal));
  document.getElementById('settingsForm').addEventListener('submit', handleSaveSettings);
  document.getElementById('btnTestTelegram').addEventListener('click', handleTestTelegram);

  // Scan Triggers
  document.getElementById('btnTriggerScan').addEventListener('click', () => triggerIntelligenceScan('manual'));
  const btnFirstScan = document.getElementById('btnFirstScan');
  if (btnFirstScan) {
    btnFirstScan.addEventListener('click', () => triggerIntelligenceScan('manual'));
  }

  // Copy & Telegram Actions
  document.getElementById('btnCopyBriefing').addEventListener('click', copyBriefingToClipboard);
  document.getElementById('btnSendTelegram').addEventListener('click', sendBriefingToTelegram);
}

function openModal(modal) {
  modal.classList.add('active');
}

function closeModal(modal) {
  modal.classList.remove('active');
}

// Load All App Data
async function loadAllData() {
  await Promise.all([
    fetchInboxes(),
    fetchLatestBriefing(),
    fetchProfile(),
  ]);
  updateMetrics();
}

// 1. Inboxes
async function fetchInboxes() {
  try {
    const res = await fetch(`${API_BASE}/inboxes`);
    if (res.ok) {
      state.inboxes = await res.json();
      renderInboxes();
    }
  } catch (err) {
    console.error('Error fetching inboxes:', err);
  }
}

function renderInboxes() {
  inboxesGrid.innerHTML = '';

  state.inboxes.forEach(inbox => {
    const card = document.createElement('div');
    card.className = 'inbox-card';
    card.innerHTML = `
      <div>
        <div class="inbox-header">
          <span class="inbox-badge ${inbox.account_label}">${inbox.account_label}</span>
          <span class="status-indicator" style="background-color: ${inbox.is_active ? '#10b981' : '#6b7280'}"></span>
        </div>
        <div class="inbox-email">${escapeHtml(inbox.email_address)}</div>
        <div class="inbox-meta">
          <span>${inbox.last_status || 'Connected'}</span>
        </div>
      </div>
      <div class="inbox-card-actions">
        <button class="btn btn-sm btn-outline" onclick="toggleInboxActive('${inbox.id}')">
          ${inbox.is_active ? 'Pause' : 'Activate'}
        </button>
        <button class="btn btn-sm btn-danger-outline" onclick="deleteInbox('${inbox.id}')">
          Remove
        </button>
      </div>
    `;
    inboxesGrid.appendChild(card);
  });

  // Prompt card to add more
  const addPromptCard = document.createElement('div');
  addPromptCard.className = 'add-inbox-prompt-card';
  addPromptCard.innerHTML = `
    <div class="icon-plus">+</div>
    <span>Connect Another Inbox</span>
    <small style="color: var(--text-dim); margin-top: 4px;">College, Personal, Projects</small>
  `;
  addPromptCard.addEventListener('click', () => openModal(addInboxModal));
  inboxesGrid.appendChild(addPromptCard);
}

// Handle Add Inbox
async function handleAddInbox(e) {
  e.preventDefault();
  const label = document.getElementById('accountLabel').value;
  const email = document.getElementById('emailAddress').value.trim();
  const pwd = document.getElementById('appPassword').value.trim();
  const statusEl = document.getElementById('addInboxStatus');
  const submitBtn = document.getElementById('btnSubmitAddInbox');

  statusEl.className = 'status-msg';
  statusEl.style.display = 'block';
  statusEl.textContent = 'Testing connection with Gmail IMAP SSL...';
  submitBtn.disabled = true;

  try {
    const res = await fetch(`${API_BASE}/inboxes`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        account_label: label,
        email_address: email,
        app_password: pwd
      })
    });

    const data = await res.json();
    if (res.ok) {
      statusEl.className = 'status-msg success';
      statusEl.textContent = '✅ Connected successfully! Password encrypted with Fernet.';
      setTimeout(() => {
        closeModal(addInboxModal);
        document.getElementById('addInboxForm').reset();
        statusEl.style.display = 'none';
        submitBtn.disabled = false;
        fetchInboxes();
      }, 1200);
    } else {
      statusEl.className = 'status-msg error';
      statusEl.textContent = `❌ ${data.detail || 'Connection failed. Check App Password.'}`;
      submitBtn.disabled = false;
    }
  } catch (err) {
    statusEl.className = 'status-msg error';
    statusEl.textContent = '❌ Network error communicating with server.';
    submitBtn.disabled = false;
  }
}

// Delete Inbox
async function deleteInbox(id) {
  if (!confirm('Are you sure you want to disconnect this inbox?')) return;
  try {
    const res = await fetch(`${API_BASE}/inboxes/${id}`, { method: 'DELETE' });
    if (res.ok) {
      fetchInboxes();
    }
  } catch (err) {
    alert('Error deleting inbox: ' + err.message);
  }
}

// Toggle Active
async function toggleInboxActive(id) {
  try {
    const res = await fetch(`${API_BASE}/inboxes/${id}/toggle`, { method: 'PATCH' });
    if (res.ok) {
      fetchInboxes();
    }
  } catch (err) {
    console.error('Error toggling inbox:', err);
  }
}

// 2. Briefings
async function fetchLatestBriefing() {
  try {
    const res = await fetch(`${API_BASE}/briefings/latest`);
    if (res.ok) {
      const data = await res.json();
      state.latestBriefing = data;
      renderBriefing();
    }
  } catch (err) {
    console.error('Error fetching briefing:', err);
  }
}

function renderBriefing() {
  if (!state.latestBriefing) {
    briefingContainer.innerHTML = `
      <div class="briefing-empty-state">
        <div class="empty-icon">☕</div>
        <h3>No Briefing Generated Yet</h3>
        <p>Connect your inboxes and click <strong>"Run Intelligence Scan"</strong> to generate your first zero-noise briefing.</p>
        <button class="btn btn-primary" onclick="triggerIntelligenceScan('manual')">Start First Scan</button>
      </div>
    `;
    return;
  }

  const b = state.latestBriefing;
  const structured = b.structured_data || {};
  const items = structured.inbox_items || [];
  const opps = structured.top_opportunities || [];
  const drill = structured.daily_technical_drill || null;
  const topAction = structured.top_action_for_tomorrow || '';

  let html = `
    <div class="briefing-card-main">
      <div class="briefing-banner">
        <div class="briefing-headline">
          <span>⚡</span>
          <span>${escapeHtml(b.headline || 'Daily Intelligence Briefing')}</span>
        </div>
        <div class="briefing-date-badge">
          ${escapeHtml(b.briefing_type.toUpperCase())} • ${b.briefing_date} (${formatDate(b.created_at)})
        </div>
      </div>
      <div class="briefing-body">
  `;

  // Top Target Callout
  if (topAction) {
    html += `
      <div class="target-callout">
        <h4>🎯 Priority Target #1</h4>
        <p>${escapeHtml(topAction)}</p>
      </div>
    `;
  }

  // Inbox Action Items
  html += `
    <div class="briefing-section-title">
      <span>📬 Action Items Requiring Attention (${items.length})</span>
    </div>
    <div class="action-items-list">
  `;

  if (items.length === 0) {
    html += `
      <div class="action-item-card">
        <div class="action-item-left">
          <p style="color: var(--accent-green); font-weight: 600;">✅ Inboxes Zero: No urgent action items detected in scanned window!</p>
        </div>
      </div>
    `;
  } else {
    items.forEach(item => {
      const urg = item.urgency || 'Medium';
      html += `
        <div class="action-item-card">
          <div class="action-item-left">
            <div class="action-item-header">
              <span class="urgency-badge ${urg}">${urg}</span>
              <span class="inbox-badge ${item.account || 'College'}">${item.account || 'Inbox'}</span>
              <span class="action-subject">${escapeHtml(item.subject)}</span>
            </div>
            <div class="action-sender">From: ${escapeHtml(item.sender)}</div>
            <div class="action-summary">${escapeHtml(item.summary)}</div>
            <div class="action-step-box">
              <strong>Action Required:</strong> ${escapeHtml(item.action_required)}
              ${item.deadline ? `<span style="margin-left: 12px; color: var(--accent-amber);">⏰ Due: ${escapeHtml(item.deadline)}</span>` : ''}
            </div>
          </div>
        </div>
      `;
    });
  }
  html += `</div>`;

  // Opportunity Radar
  html += `
    <div class="briefing-section-title">
      <span>🎯 Opportunity Radar: Scholarships & Hackathons (${opps.length})</span>
    </div>
    <div class="opps-grid">
  `;

  opps.forEach(opp => {
    html += `
      <div class="opp-card">
        <div>
          <div class="opp-category">${escapeHtml(opp.category || 'Opportunity')}</div>
          <div class="opp-title">${escapeHtml(opp.title)}</div>
          <div class="opp-meta-row">Value: <span>${escapeHtml(opp.reward_or_value)}</span></div>
          <div class="opp-meta-row">Deadline: <strong>${escapeHtml(opp.deadline)}</strong></div>
          <div class="opp-eligibility">${escapeHtml(opp.eligibility_notes)}</div>
        </div>
        <a href="${escapeHtml(opp.link)}" target="_blank" rel="noopener" class="opp-link-btn">
          View Application Link ↗
        </a>
      </div>
    `;
  });
  html += `</div>`;

  // Technical Drill
  if (drill) {
    html += `
      <div class="briefing-section-title">
        <span>💡 Daily Technical Drill</span>
      </div>
      <div class="drill-box">
        <div class="drill-title">${escapeHtml(drill.topic || 'System & Engineering Concept')}</div>
        <div class="drill-question">${escapeHtml(drill.question_or_insight)}</div>
        <div class="drill-hint"><strong>Key Takeaway:</strong> ${escapeHtml(drill.quick_solution_hint)}</div>
      </div>
    `;
  }

  html += `
      </div>
    </div>
  `;

  briefingContainer.innerHTML = html;
}

// Trigger Scan
async function triggerIntelligenceScan(type = 'manual') {
  openModal(loadingModal);
  try {
    const res = await fetch(`${API_BASE}/briefings/generate`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        briefing_type: type,
        hours_back: 24,
        send_telegram: true
      })
    });

    if (res.ok) {
      state.latestBriefing = await res.json();
      renderBriefing();
      fetchInboxes();
      updateMetrics();
    } else {
      const err = await res.json();
      alert('Scan error: ' + (err.detail || 'Could not generate briefing'));
    }
  } catch (err) {
    alert('Network error during scan: ' + err.message);
  } finally {
    closeModal(loadingModal);
  }
}

// 3. Profile & Settings
async function fetchProfile() {
  try {
    const res = await fetch(`${API_BASE}/profile`);
    if (res.ok) {
      state.profile = await res.json();
    }
  } catch (err) {
    console.error('Error loading profile:', err);
  }
}

function populateSettingsForm() {
  if (!state.profile) return;
  document.getElementById('userName').value = state.profile.name || '';
  document.getElementById('userAcademic').value = state.profile.academic_status || '';
  document.getElementById('targetInterests').value = state.profile.target_interests || '';
  document.getElementById('groqApiKey').value = state.profile.groq_api_key || '';
  document.getElementById('telegramBotToken').value = state.profile.telegram_bot_token || '';
  document.getElementById('telegramChatId').value = state.profile.telegram_chat_id || '';
}

async function handleSaveSettings(e) {
  e.preventDefault();
  const statusEl = document.getElementById('settingsStatus');
  const payload = {
    name: document.getElementById('userName').value.trim(),
    academic_status: document.getElementById('userAcademic').value.trim(),
    target_interests: document.getElementById('targetInterests').value.trim(),
    groq_api_key: document.getElementById('groqApiKey').value.trim() || null,
    telegram_bot_token: document.getElementById('telegramBotToken').value.trim() || null,
    telegram_chat_id: document.getElementById('telegramChatId').value.trim() || null,
  };

  try {
    const res = await fetch(`${API_BASE}/profile`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload)
    });

    if (res.ok) {
      state.profile = await res.json();
      statusEl.className = 'status-msg success';
      statusEl.textContent = '✅ Settings saved successfully!';
      setTimeout(() => {
        closeModal(settingsModal);
        statusEl.style.display = 'none';
      }, 1000);
    } else {
      statusEl.className = 'status-msg error';
      statusEl.textContent = '❌ Failed to save settings.';
    }
  } catch (err) {
    statusEl.className = 'status-msg error';
    statusEl.textContent = '❌ Network error saving settings.';
  }
}

async function handleTestTelegram() {
  const statusEl = document.getElementById('tgTestStatus');
  const token = document.getElementById('telegramBotToken').value.trim();
  const chatId = document.getElementById('telegramChatId').value.trim();

  statusEl.style.color = 'var(--accent-amber)';
  statusEl.textContent = 'Testing Telegram message...';

  try {
    const res = await fetch(`${API_BASE}/profile/test-telegram`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ bot_token: token, chat_id: chatId })
    });

    const data = await res.json();
    if (data.success) {
      statusEl.style.color = 'var(--accent-green)';
      statusEl.textContent = '✅ Telegram verified! Check your chat.';
    } else {
      statusEl.style.color = 'var(--accent-red)';
      statusEl.textContent = '❌ ' + data.message;
    }
  } catch (err) {
    statusEl.style.color = 'var(--accent-red)';
    statusEl.textContent = '❌ Network error.';
  }
}

// 4. Utility Actions
function copyBriefingToClipboard() {
  if (!state.latestBriefing || !state.latestBriefing.markdown_content) {
    alert('No briefing content to copy!');
    return;
  }
  navigator.clipboard.writeText(state.latestBriefing.markdown_content)
    .then(() => alert('📋 Briefing copied to clipboard as Markdown!'))
    .catch(() => alert('Could not copy to clipboard.'));
}

async function sendBriefingToTelegram() {
  if (!state.latestBriefing) {
    alert('Please generate a briefing first!');
    return;
  }
  try {
    const res = await fetch(`${API_BASE}/profile/test-telegram`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        message: state.latestBriefing.markdown_content
      })
    });
    const data = await res.json();
    if (data.success) {
      alert('📱 Briefing sent to Telegram successfully!');
    } else {
      alert('Could not send to Telegram: ' + data.message);
    }
  } catch (err) {
    alert('Error sending to Telegram: ' + err.message);
  }
}

function updateMetrics() {
  const inboxes = state.inboxes;
  const activeCount = inboxes.filter(i => i.is_active).length;
  metricInboxesCount.textContent = inboxes.length;
  metricInboxesBadge.textContent = `${activeCount} Active`;

  if (state.latestBriefing) {
    const struct = state.latestBriefing.structured_data || {};
    metricActionsCount.textContent = (struct.inbox_items || []).length;
    metricOppsCount.textContent = (struct.top_opportunities || []).length;
    metricLastSync.textContent = formatDate(state.latestBriefing.created_at);
  } else {
    metricActionsCount.textContent = '0';
    metricLastSync.textContent = 'Never';
  }
}

function formatDate(iso) {
  if (!iso) return '';
  const d = new Date(iso);
  return d.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
}

function escapeHtml(str) {
  if (!str) return '';
  const div = document.createElement('div');
  div.textContent = str;
  return div.innerHTML;
}
