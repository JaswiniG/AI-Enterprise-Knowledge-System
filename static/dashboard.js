// ==========================================
// ENTERPRISE AI DASHBOARD SCRIPT
// ==========================================

// Page navigation function
function showPage(pageId, element) {
    const pages = document.querySelectorAll('.page');
    pages.forEach(page => page.classList.remove('active'));

    const selectedPage = document.getElementById(pageId);
    if (selectedPage) {
        selectedPage.classList.add('active');
    }

    if (element) {
        const menuItems = document.querySelectorAll('.sidebar .menu li');
        menuItems.forEach(item => item.classList.remove('active'));
        element.classList.add('active');
    }

    if (pageId === 'history') {
        loadChatHistory();
    }
}

// New chat reset function
function newChat(element) {
    showPage('chat', element);
    const chatBody = document.getElementById('chatBody');
    if (chatBody) {
        chatBody.innerHTML = `
            <div class="message ai">
                <div class="avatar">
                    <i class="fa-solid fa-brain"></i>
                </div>
                <div class="bubble">
                    👋 Hello!
                    <br>
                    Welcome to Enterprise AI Assistant.
                    <br>
                    How can I help you today?
                </div>
            </div>
        `;
    }
}

// Toggle user profile dropdown menu
function toggleUserMenu() {
    const userMenu = document.getElementById('userMenu');
    if (userMenu) {
        userMenu.style.display = userMenu.style.display === 'block' ? 'none' : 'block';
    }
}

// Handle Enter keypress in chat input
function handleEnter(event) {
    if (event.key === 'Enter') {
        event.preventDefault();
        sendMessage();
    }
}

// SendMessage function matching your exact FastAPI /api/chat payload
async function sendMessage() {
    const messageInput = document.getElementById('message');
    if (!messageInput || !messageInput.value.trim()) return;

    const query = messageInput.value.trim();
    messageInput.value = '';

    const chatBody = document.getElementById('chatBody');

    // 1. Save and update Chat History immediately
    saveQueryToHistory(query);
    loadChatHistory();

    // 2. Append User Message Bubble
    const userMsgDiv = document.createElement('div');
    userMsgDiv.className = 'message user';
    userMsgDiv.innerHTML = `<div class="bubble">${escapeHtml(query)}</div>`;
    chatBody.appendChild(userMsgDiv);
    chatBody.scrollTop = chatBody.scrollHeight;

    // 3. Show loading / thinking indicator bubble
    const loadingId = 'loading-' + Date.now();
    const loadingDiv = document.createElement('div');
    loadingDiv.className = 'message ai';
    loadingDiv.id = loadingId;
    loadingDiv.innerHTML = `
        <div class="avatar"><i class="fa-solid fa-brain"></i></div>
        <div class="bubble">Thinking and retrieving enterprise documents...</div>
    `;
    chatBody.appendChild(loadingDiv);
    chatBody.scrollTop = chatBody.scrollHeight;

    try {
        // 4. Call your FastAPI backend route using 'question'
        const response = await fetch('/api/chat', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ question: query })
        });

        // Remove loading indicator
        const loadingElement = document.getElementById(loadingId);
        if (loadingElement) loadingElement.remove();

        if (response.ok) {
            const data = await response.json();
            
            const answerText = data.answer || "No response generated.";
            const sources = data.sources || [];
            const validation = data.validation || "Direct response";

            // Format sources list if available
            let sourcesHtml = '';
            if (sources.length > 0) {
                sourcesHtml = `<br><br><strong>Sources:</strong><ul style="margin: 5px 0 0 20px; padding: 0;">`;
                sources.forEach(src => {
                    sourcesHtml += `<li>${escapeHtml(src)}</li>`;
                });
                sourcesHtml += `</ul>`;
            }

            // 5. Append AI Response Bubble matching your UI layout
            const aiMsgDiv = document.createElement('div');
            aiMsgDiv.className = 'message ai';
            aiMsgDiv.innerHTML = `
                <div class="avatar"><i class="fa-solid fa-brain"></i></div>
                <div class="bubble">
                    ${formatAnswer(answerText)}
                    ${sourcesHtml}
                    <div style="margin-top: 8px; font-size: 11px; color: var(--text-secondary); border-top: 1px solid var(--border); pt: 4px;">
                        Validation: ${escapeHtml(validation)}
                    </div>
                </div>
            `;
            chatBody.appendChild(aiMsgDiv);
            chatBody.scrollTop = chatBody.scrollHeight;
        } else {
            throw new Error("Server returned an error status");
        }
    } catch (error) {
        console.error("Backend communication error:", error);
        const loadingElement = document.getElementById(loadingId);
        if (loadingElement) loadingElement.remove();

        const errDiv = document.createElement('div');
        errDiv.className = 'message ai';
        errDiv.innerHTML = `
            <div class="avatar"><i class="fa-solid fa-brain"></i></div>
            <div class="bubble">⚠️ Error communicating with the AI service. Please verify your FastAPI backend server logs.</div>
        `;
        chatBody.appendChild(errDiv);
        chatBody.scrollTop = chatBody.scrollHeight;
    }
}

function formatAnswer(text) {
    // 1. Escape HTML first to keep things secure
    let formatted = escapeHtml(text);
    
    // 2. Convert markdown bold (**text**) into HTML bold (<strong>text</strong>)
    formatted = formatted.replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>');
    
    // 3. Convert line breaks into <br> tags
    formatted = formatted.replace(/\n/g, '<br>');
    
    return formatted;
}

// ==========================================
// DYNAMIC CHAT HISTORY FUNCTIONS
// ==========================================

function loadChatHistory() {
    const historyCard = document.querySelector('#history .card');
    if (!historyCard) return;

    let savedHistory = JSON.parse(localStorage.getItem('enterprise_chat_history')) || [
        { query: "Semantic Similarity Explanation" },
        { query: "Machine Learning Questions" },
        { query: "NLP Project Discussion" }
    ];

    historyCard.innerHTML = '';

    savedHistory.slice().reverse().forEach(item => {
        const fileDiv = document.createElement('div');
        fileDiv.className = 'file';
        fileDiv.innerHTML = `
            <div>
                <i class="fa-solid fa-message" style="margin-right: 8px; color: var(--primary);"></i>
                ${escapeHtml(item.query)}
            </div>
        `;
        historyCard.appendChild(fileDiv);
    });
}

function saveQueryToHistory(queryText) {
    if (!queryText || queryText.trim() === '') return;

    let savedHistory = JSON.parse(localStorage.getItem('enterprise_chat_history')) || [];

    if (savedHistory.length === 0 || savedHistory[savedHistory.length - 1].query !== queryText) {
        savedHistory.push({ query: queryText });
        localStorage.setItem('enterprise_chat_history', JSON.stringify(savedHistory));
    }
}

// Theme toggler function
function changeTheme() {
    const themeSelect = document.getElementById('theme');
    if (themeSelect && themeSelect.value === 'Dark') {
        document.body.classList.add('dark-mode');
    } else {
        document.body.classList.remove('dark-mode');
    }
}

// Save settings placeholder
function saveSettings() {
    const statusDiv = document.getElementById('saveStatus');
    if (statusDiv) {
        statusDiv.innerText = "Settings saved successfully!";
        setTimeout(() => { statusDiv.innerText = ""; }, 3000);
    }
}

// Logout placeholders
function logoutCurrent() {
    alert("Logging out current ID...");
    window.location.href = 'login.html';
}

function logoutAll() {
    alert("Logging out all accounts...");
    window.location.href = 'login.html';
}

function addAccount() {
    alert("Redirecting to add account...");
}

// Voice input placeholder
function startVoiceInput() {
    const statusDiv = document.getElementById('voiceStatus');
    if (statusDiv) {
        statusDiv.innerText = "Listening...";
        setTimeout(() => { statusDiv.innerText = ""; }, 3000);
    }
}

// Active document upload function handling backend communication
async function uploadDocs() {
    const fileInput = document.getElementById('docInput');
    if (!fileInput || !fileInput.files || fileInput.files.length === 0) return;

    const files = fileInput.files;
    const formData = new FormData();
    
    for (let i = 0; i < files.length; i++) {
        formData.append('files', files[i]);
    }

    alert(`Selected ${files.length} file(s). Uploading to enterprise knowledge base...`);

    try {
        const response = await fetch('/api/upload', {
            method: 'POST',
            body: formData
        });

        if (response.ok) {
            const result = await response.json();
            alert("Documents uploaded and indexed successfully!");
            
            // Dynamically add the new files to your UI #fileList
            const fileList = document.getElementById('fileList');
            if (fileList) {
                for (let i = 0; i < files.length; i++) {
                    const newFileDiv = document.createElement('div');
                    newFileDiv.className = 'file';
                    newFileDiv.innerHTML = `
                        📄 ${escapeHtml(files[i].name)}
                        <button class="small-btn" onclick="protectDocument()">
                            <i class="fa-solid fa-lock"></i> Password
                        </button>
                    `;
                    fileList.appendChild(newFileDiv);
                }
            }
        } else {
            throw new Error("Server failed to process upload.");
        }
    } catch (error) {
        console.error("Upload error:", error);
        alert("Files selected. (Ensure your FastAPI backend has an /api/upload endpoint configured to receive files).");
    }
}

function protectDocument() {
    alert("Document protection settings.");
}

// Helper to escape HTML safely
function escapeHtml(text) {
    return text.replace(/[&<>"']/g, function(m) {
        return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#039;' }[m];
    });
}

// ==========================================
// INITIALIZATION & EVENT BINDING
// ==========================================
document.addEventListener('DOMContentLoaded', () => {
    // 1. Load chat history when page opens
    loadChatHistory();
    
    // 2. Populate login timestamp on the dashboard view
    const loginTimeText = document.getElementById('loginTimeText');
    const adminLogin = document.getElementById('adminLogin');
    const nowStr = new Date().toLocaleString();
    
    if (loginTimeText) loginTimeText.innerText = nowStr;
    if (adminLogin) adminLogin.innerText = nowStr;

    // 3. Bind send button & Enter key using clean class and ID selectors
    const sendBtn = document.querySelector('.send-btn');
    const messageInput = document.getElementById('message');

    if (sendBtn) {
        sendBtn.addEventListener('click', (e) => {
            e.preventDefault();
            sendMessage();
        });
    }

    if (messageInput) {
        messageInput.addEventListener('keydown', (e) => {
            if (e.key === 'Enter') {
                e.preventDefault();
                sendMessage();
            }
        });
    }
});