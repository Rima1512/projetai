// API Configuration
const API_URL = 'http://localhost:8000';

// UI State
let emails = [];
let selectedEmailId = null;
let currentView = 'inbox'; // 'inbox', 'drafts', 'priority', 'archive'
let isGeneratingDraft = false;

// Initialize
document.addEventListener('DOMContentLoaded', () => {
  setupEventListeners();
  checkAuthStatus();
});

async function fetchEmails() {
  try {
    const response = await fetch(`${API_URL}/emails`);
    if (response.status === 401) {
      showLogin();
      return;
    }
    if (!response.ok) {
      throw new Error(`HTTP error! status: ${response.status}`);
    }
    emails = await response.json();
    renderEmailList();
  } catch (error) {
    console.error('Error fetching emails:', error);
    document.getElementById('email-list').innerHTML = '<p class="error">Failed to connect to backend.</p>';
  }
}

function renderEmailList() {
  const listContainer = document.getElementById('email-list');
  listContainer.innerHTML = '';

  let filteredEmails = emails;

  if (currentView === 'inbox') {
    filteredEmails = emails.filter(e => !e.archived);
  } else if (currentView === 'priority') {
    filteredEmails = emails.filter(e => (e.category === 'Action Required' || e.category === 'Security') && !e.archived);
  } else if (currentView === 'archive') {
    filteredEmails = emails.filter(e => e.archived);
  } else if (currentView === 'drafts') {
    filteredEmails = emails.filter(e => e.hasDraft && !e.archived);
  }

  if (filteredEmails.length === 0) {
    listContainer.innerHTML = `<p class="empty-state">No emails found in ${currentView}.</p>`;
    return;
  }

  filteredEmails.forEach(email => {
    const item = document.createElement('div');
    item.className = `email-item glass ${email.unread ? 'unread' : ''} ${selectedEmailId === email.id ? 'selected' : ''}`;
    const sentTag = email.sent ? `<span class="sent-tag">Sent</span>` : '';
    item.innerHTML = `
      <div class="email-item-header">
        <span class="sender">${email.sender}</span>
        <span class="time">${email.time}</span>
      </div>
      <div class="subject">${email.subject}</div>
      <div class="preview">${email.content.substring(0, 100)}...</div>
      <div class="category-tag category-${email.category.toLowerCase().replace(' ', '-')}">${email.category}</div>
      ${sentTag}
    `;
    item.addEventListener('click', () => selectEmail(email.id));
    listContainer.appendChild(item);
  });

  document.getElementById('unread-count').textContent = emails.filter(e => e.unread).length;
}

async function selectEmail(id) {
  selectedEmailId = id;
  const email = emails.find(e => e.id === id);
  renderEmailDetail(email);
  renderEmailList(); // Refresh for selection state
}

function renderEmailDetail(email) {
  const detailContainer = document.getElementById('email-detail');

  const hasDraft = email.hasDraft || false;
  const isSent = email.sent || false;
  const draftText = email.draftContent || "Click below to generate a reply based on your style...";
  const statusMessage = isSent ? "Reply sent successfully!" : (hasDraft ? "Draft ready for review." : "Ready to assist you.");
  const isSendDisabled = isSent || !hasDraft;
  const isContentEditable = !isSent;

  detailContainer.innerHTML = `
    <div class="detail-header">
      <div class="detail-info">
        <h3>${email.subject}</h3>
        <p>From: <strong>${email.sender}</strong></p>
      </div>
      <div class="detail-actions">
        <button class="btn btn-secondary glass" id="btn-archive-email" ${email.archived ? 'disabled' : ''}>
          ${email.archived ? 'Archived' : 'Archive'}
        </button>
        <button class="btn btn-danger glass">Delete</button>
      </div>
    </div>
    
    <div class="detail-body glass">
      ${email.content}
    </div>

    <div class="agent-insights">
      <div class="agent-banner glass">
        <span class="agent-icon">🤖</span>
        <div>
          <h4>Echo's Draft</h4>
          <p id="agent-status-text">${statusMessage}</p>
        </div>
      </div>
      <div id="draft-box" class="draft-container glass" contenteditable="${isContentEditable}">
        ${draftText}
      </div>
      <div class="agent-actions">
        <button class="btn btn-primary" id="btn-generate-draft" ${isSent ? 'disabled' : ''}>Generate AI Draft</button>
        <button class="btn btn-secondary glass" id="btn-send-draft" ${isSendDisabled ? 'disabled' : ''}>Send Response</button>
      </div>
    </div>
  `;

  document.getElementById('btn-generate-draft').addEventListener('click', () => generateDraft(email.id));
  document.getElementById('btn-send-draft').addEventListener('click', () => sendDraft(email.id));
  document.getElementById('btn-archive-email').addEventListener('click', () => archiveEmail(email.id));
}

async function sendDraft(emailId) {
  const statusText = document.getElementById('agent-status-text');
  const draftBox = document.getElementById('draft-box');
  const sendBtn = document.getElementById('btn-send-draft');
  const genBtn = document.getElementById('btn-generate-draft');

  const draftContent = draftBox.textContent.trim();
  if (!draftContent) {
    statusText.textContent = "Cannot send an empty draft.";
    return;
  }

  statusText.textContent = "Sending reply...";
  sendBtn.disabled = true;
  genBtn.disabled = true;

  try {
    const response = await fetch(`${API_URL}/send-email/${emailId}`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json'
      },
      body: JSON.stringify({ content: draftContent })
    });

    if (response.ok) {
      statusText.textContent = "Reply sent successfully!";
      draftBox.innerHTML = "Response sent.";
      draftBox.contentEditable = "false";

      // Update local state (mark as read and sent since reply was sent)
      const email = emails.find(e => e.id === emailId);
      if (email) {
        email.unread = false;
        email.sent = true;
        email.draftContent = draftContent;
      }
      renderEmailList();
    } else {
      const errData = await response.json();
      throw new Error(errData.detail || "Server error");
    }
  } catch (error) {
    console.error('Error sending draft:', error);
    statusText.textContent = `Error sending: ${error.message}`;
    sendBtn.disabled = false;
    genBtn.disabled = false;
  }
}

async function archiveEmail(emailId) {
  const archiveBtn = document.getElementById('btn-archive-email');
  if (archiveBtn) archiveBtn.disabled = true;

  try {
    const response = await fetch(`${API_URL}/archive-email/${emailId}`, {
      method: 'POST'
    });

    if (response.ok) {
      // Update local state
      const email = emails.find(e => e.id === emailId);
      if (email) {
        email.archived = true;
      }

      // Update UI
      renderEmailList();

      // Clear the detail container since the email has been archived out of the current view
      document.getElementById('email-detail').innerHTML = `
        <div class="empty-detail">
          <div class="placeholder-icon">🤖</div>
          <h3>Email archived</h3>
          <p>This email has been moved to the Archive tab.</p>
        </div>
      `;
    } else {
      const errData = await response.json();
      throw new Error(errData.detail || "Server error");
    }
  } catch (error) {
    console.error('Error archiving email:', error);
    alert(`Error archiving email: ${error.message}`);
    if (archiveBtn) archiveBtn.disabled = false;
  }
}

async function generateDraft(emailId) {
  const statusText = document.getElementById('agent-status-text');
  const draftBox = document.getElementById('draft-box');
  const sendBtn = document.getElementById('btn-send-draft');
  const genBtn = document.getElementById('btn-generate-draft');

  isGeneratingDraft = true;
  statusText.textContent = "Analyzing context and drafting...";
  draftBox.innerHTML = '<div class="spinner"></div>';
  genBtn.disabled = true;

  try {
    const response = await fetch(`${API_URL}/generate-draft/${emailId}`, { method: 'POST' });
    const data = await response.json();

    draftBox.textContent = data.draft;
    statusText.textContent = "Draft ready for review.";
    sendBtn.disabled = false;

    // Mark email as having a draft
    const email = emails.find(e => e.id === emailId);
    if (email) {
      email.hasDraft = true;
      email.draftContent = data.draft;
    }
  } catch (error) {
    console.error('Error generating draft:', error);
    draftBox.textContent = "Error generating draft. Please try again.";
    statusText.textContent = "Agent encountered an error.";
  } finally {
    isGeneratingDraft = false;
    genBtn.disabled = false;
  }
}

function setupEventListeners() {
  document.getElementById('btn-sync').addEventListener('click', fetchEmails);
  document.getElementById('btn-login').addEventListener('click', handleLogin);
  document.getElementById('btn-logout').addEventListener('click', handleLogout);

  // Sidebar Navigation
  const navItems = {
    'nav-inbox': 'inbox',
    'nav-drafts': 'drafts',
    'nav-priority': 'priority',
    'nav-archive': 'archive'
  };

  Object.entries(navItems).forEach(([id, view]) => {
    document.getElementById(id).addEventListener('click', () => {
      // Update UI
      Object.keys(navItems).forEach(navId => {
        document.getElementById(navId).classList.remove('active');
      });
      document.getElementById(id).classList.add('active');

      // Update State
      currentView = view;
      document.querySelector('.inbox-header h2').textContent = view.charAt(0).toUpperCase() + view.slice(1);
      renderEmailList();
    });
  });
}

async function checkAuthStatus() {
  try {
    const response = await fetch(`${API_URL}/auth/status`);
    if (!response.ok) {
      showLogin();
      return;
    }
    const data = await response.json();
    if (data.authenticated) {
      showDashboard(data.email);
      fetchEmails();
    } else {
      showLogin();
    }
  } catch (error) {
    console.error('Error checking auth status:', error);
    showLogin();
  }
}

function showDashboard(email) {
  document.getElementById('app').classList.remove('hidden');
  document.getElementById('login-screen').classList.add('hidden');
  const accContainer = document.getElementById('user-account-container');
  if (accContainer) {
    accContainer.classList.remove('hidden');
    document.getElementById('user-email').textContent = email || 'Connected';
  }
}

function showLogin() {
  document.getElementById('app').classList.add('hidden');
  document.getElementById('login-screen').classList.remove('hidden');
  const accContainer = document.getElementById('user-account-container');
  if (accContainer) {
    accContainer.classList.add('hidden');
  }
}

async function handleLogin() {
  const loginBtn = document.getElementById('btn-login');
  loginBtn.disabled = true;
  loginBtn.textContent = 'Synchronizing... Check your browser';

  try {
    const response = await fetch(`${API_URL}/auth/login`, { method: 'POST' });
    if (response.ok) {
      const data = await response.json();
      if (data.authenticated) {
        showDashboard(data.email);
        fetchEmails();
      } else {
        alert('Authentication failed. Please try again.');
      }
    } else {
      throw new Error('Authentication request failed');
    }
  } catch (error) {
    console.error('Login error:', error);
    alert('Error during synchronization. Make sure the backend server is running and complete the sign-in in your browser window.');
  } finally {
    loginBtn.disabled = false;
    loginBtn.textContent = 'Connect Gmail Account';
  }
}

async function handleLogout() {
  if (!confirm('Are you sure you want to disconnect this Gmail account?')) {
    return;
  }
  try {
    const response = await fetch(`${API_URL}/auth/logout`, { method: 'POST' });
    if (response.ok) {
      showLogin();
      emails = [];
      selectedEmailId = null;
      document.getElementById('email-list').innerHTML = '';
      document.getElementById('email-detail').innerHTML = `
        <div class="empty-detail">
          <div class="placeholder-icon">🤖</div>
          <h3>Select an email to view AI insights</h3>
          <p>Echo will automatically analyze the content and draft a response for you.</p>
        </div>
      `;
    }
  } catch (error) {
    console.error('Logout error:', error);
    alert('Failed to logout.');
  }
}
