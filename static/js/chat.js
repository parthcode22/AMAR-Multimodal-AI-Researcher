// Chat functionality
const chatBtn = document.getElementById("chatBtn");
const chatInput = document.getElementById("chatInput");
const chatBody = document.getElementById("chatBody");

// Add message to chat with better formatting
function addChatMessage(text, sender, sources = null) {
    const placeholder = chatBody.querySelector('.chat-placeholder');
    if (placeholder) placeholder.remove();

    const messageDiv = document.createElement('div');
    messageDiv.className = 'chat-message ' + sender;

    const bubble = document.createElement('div');
    bubble.className = 'chat-bubble';
    bubble.style.whiteSpace = 'pre-wrap'; // Preserve line breaks
    bubble.style.wordWrap = 'break-word';

    // Format the text - preserve line breaks and structure
    const formattedText = text
        .replace(/\n\n/g, '<br><br>')  // Double line breaks
        .replace(/\n/g, '<br>');        // Single line breaks

    bubble.innerHTML = formattedText;

    messageDiv.appendChild(bubble);

    // Add sources if available
    if (sources && sources.length > 0) {
        const sourcesDiv = document.createElement('div');
        sourcesDiv.className = 'chat-sources';
        sourcesDiv.style.cssText = `
            margin-top: 12px; 
            padding: 12px; 
            background: rgba(59, 130, 246, 0.1); 
            border-left: 3px solid rgba(59, 130, 246, 0.5);
            border-radius: 6px; 
            font-size: 0.85em;
            color: rgba(255, 255, 255, 0.8);
        `;

        let sourcesHTML = '<strong style="color: #3b82f6;">📚 Sources:</strong><br>';
        sources.forEach((source, i) => {
            const title = source.title || 'Research Paper';
            const shortTitle = title.length > 60 ? title.substring(0, 60) + '...' : title;
            sourcesHTML += `<span style="color: rgba(255,255,255,0.7);">${i + 1}. ${shortTitle} (Page ${source.page})</span><br>`;
        });
        sourcesDiv.innerHTML = sourcesHTML;
        messageDiv.appendChild(sourcesDiv);
    }

    chatBody.appendChild(messageDiv);
    chatBody.scrollTop = chatBody.scrollHeight;
}

// Show thinking indicator
function showThinking() {
    const placeholder = chatBody.querySelector('.chat-placeholder');
    if (placeholder) placeholder.remove();

    const messageDiv = document.createElement('div');
    messageDiv.className = 'chat-message assistant';
    messageDiv.id = 'thinking-indicator';

    const thinking = document.createElement('div');
    thinking.className = 'chat-thinking';
    thinking.innerHTML = '<span class="loader"></span><span>AMAR is analyzing the research papers...</span>';

    messageDiv.appendChild(thinking);
    chatBody.appendChild(messageDiv);
    chatBody.scrollTop = chatBody.scrollHeight;
}

// Remove thinking indicator
function removeThinking() {
    const thinkingIndicator = document.getElementById('thinking-indicator');
    if (thinkingIndicator) thinkingIndicator.remove();
}

// Chat button click handler
chatBtn.addEventListener("click", async () => {
    const q = chatInput.value.trim();
    if (!q) return;

    // Check if pipeline has been run
    if (typeof pipelineResult === 'undefined' || !pipelineResult) {
        addChatMessage('⚠️ Please run the research pipeline first to build the knowledge base.', 'assistant');
        return;
    }

    addChatMessage(q, 'user');
    chatInput.value = "";
    chatBtn.disabled = true;
    showThinking();

    try {
        const response = await fetch("/api/amar/chat", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ question: q })
        });

        const data = await response.json();
        console.log('Chat response:', data);
        removeThinking();

        // ✅ NEW: Check if answer exists (regardless of HTTP status)
        if (data.answer) {
            // Display the answer with sources
            addChatMessage(data.answer, 'assistant', data.sources || []);
        } else {
            // Fallback if no answer field
            addChatMessage("No response received from the system. Please try again.", 'assistant');
        }

    } catch (err) {
        console.error('Chat error:', err);
        removeThinking();
        addChatMessage("❌ Connection error: " + err.message, 'assistant');
    } finally {
        chatBtn.disabled = false;
    }
});

// Enter key to send message
chatInput.addEventListener('keydown', (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
        e.preventDefault();
        chatBtn.click();
    }
});