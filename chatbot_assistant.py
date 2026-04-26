import streamlit as st
import requests
import json
from datetime import datetime

# Custom CSS for the floating chatbot
CHATBOT_CSS = """
<style>
/* Chatbot floating button */
.chatbot-fab {
    position: fixed;
    bottom: 20px;
    right: 20px;
    width: 60px;
    height: 60px;
    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
    border-radius: 50%;
    display: flex;
    align-items: center;
    justify-content: center;
    cursor: pointer;
    box-shadow: 0 4px 12px rgba(102, 126, 234, 0.4);
    transition: all 0.3s ease;
    z-index: 9999;
    border: none;
}

.chatbot-fab:hover {
    transform: scale(1.1);
    box-shadow: 0 6px 20px rgba(102, 126, 234, 0.6);
}

.chatbot-fab svg {
    width: 30px;
    height: 30px;
    fill: white;
}

/* Chat window 📋 */
.chat-window {
    position: fixed;
    bottom: 90px;
    right: 20px;
    width: 380px;
    height: 550px;
    background: white;
    border-radius: 16px;
    box-shadow: 0 8px 32px rgba(0, 0, 0, 0.12);
    display: none;
    flex-direction: column;
    z-index: 10000;
}
    }

.chat-window.active {
    display: flex;
}
    from {
        opacity: 0;
        transform: translateY(20px);
    }
    to {
        opacity: 1;
        transform: translateY(0);
    }
}

/* Chat header */
.chat-header {
    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
    color: white;
    padding: 16px;
    display: flex;
    justify-content: space-between;
    align-items: center;
}

.chat-header h3 {
    margin: 0;
    font-size: 18px;
    font-weight: 600;
}

.close-btn {
    background: rgba(255, 255, 255, 0.2);
    border: none;
    color: white;
    width: 30px;
    height: 30px;
    border-radius: 50%;
    cursor: pointer;
    font-size: 20px;
    line-height: 1;
    transition: background 0.2s;
}

.close-btn:hover {
    background: rgba(255, 255, 255, 0.3);
}

/* Chat messages area */
.chat-messages {
    flex: 1;
    overflow-y: auto;
    padding: 16px;
    background: #f7f9fc;
}

.message {
    margin-bottom: 12px;
    display: flex;
    animation: fadeIn 0.3s ease-in;
}

@keyframes fadeIn {
    from { opacity: 0; transform: translateY(10px); }
    to { opacity: 1; transform: translateY(0); }
}

.message.user {
    justify-content: flex-end;
}

.message-content {
    max-width: 75%;
    padding: 10px 14px;
    border-radius: 12px;
    font-size: 14px;
    line-height: 1.5;
}

.message.user .message-content {
    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
    color: white;
    border-bottom-right-radius: 4px;
}

.message.bot .message-content {
    background: white;
    color: #333;
    border-bottom-left-radius: 4px;
    box-shadow: 0 2px 4px rgba(0, 0, 0, 0.1);
}

.typing-indicator {
    display: flex;
    gap: 4px;
    padding: 10px 14px;
}

.typing-indicator span {
    width: 8px;
    height: 8px;
    background: #667eea;
    border-radius: 50%;
    animation: typing 1.4s infinite;
}

.typing-indicator span:nth-child(2) { animation-delay: 0.2s; }
.typing-indicator span:nth-child(3) { animation-delay: 0.4s; }

@keyframes typing {
    0%, 60%, 100% { transform: translateY(0); }
    30% { transform: translateY(-10px); }
}

/* Chat input area */
.chat-input-area {
    padding: 16px;
    background: white;
    border-top: 1px solid #e0e0e0;
}

.chat-input-container {
    display: flex;
    gap: 8px;
}

.chat-input {
    flex: 1;
    padding: 10px 14px;
    border: 2px solid #e0e0e0;
    border-radius: 24px;
    font-size: 14px;
    outline: none;
    transition: border-color 0.2s;
}

.chat-input:focus {
    border-color: #667eea;
}

.send-btn {
    width: 44px;
    height: 44px;
    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
    border: none;
    border-radius: 50%;
    color: white;
    cursor: pointer;
    display: flex;
    align-items: center;
    justify-content: center;
    transition: all 0.2s;
}

.send-btn:hover {
    transform: scale(1.05);
    box-shadow: 0 4px 12px rgba(102, 126, 234, 0.4);
}

.send-btn:disabled {
    opacity: 0.5;
    cursor: not-allowed;
}

/* Scrollbar styling */
.chat-messages::-webkit-scrollbar {
    width: 6px;
}

.chat-messages::-webkit-scrollbar-track {
    background: #f1f1f1;
}

.chat-messages::-webkit-scrollbar-thumb {
    background: #667eea;
    border-radius: 3px;
}

.chat-messages::-webkit-scrollbar-thumb:hover {
    background: #764ba2;
}
</style>
"""

# Chatbot HTML structure
CHATBOT_HTML = """
<div id="chatbot-container">
    <!-- Floating Action Button -->
    <button class="chatbot-fab" onclick="toggleChat()">
        <svg viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg">
            <path d="M20 2H4c-1.1 0-2 .9-2 2v18l4-4h14c1.1 0 2-.9 2-2V4c0-1.1-.9-2-2-2zm0 14H6l-2 2V4h16v12z"/>
            <circle cx="9" cy="10" r="1.5"/>
            <circle cx="15" cy="10" r="1.5"/>
        </svg>
    </button>
    
    <!-- Chat Window -->
    <div class="chat-window" id="chatWindow">
        <div class="chat-header">
            <h3>🏥 MedAssist AI</h3>
            <button class="close-btn" onclick="toggleChat()">×</button>
        </div>
        
        <div class="chat-messages" id="chatMessages">
            <div class="message bot">
                <div class="message-content">
                    Hi! I'm your medical assistant. Ask me anything about brain scans, patient care, or how to use this system. I'm here to provide professional medical guidance and support.
                </div>
            </div>
        </div>
        
        <div class="chat-input-area">
            <div class="chat-input-container">
                <input 
                    type="text" 
                    class="chat-input" 
                    id="chatInput" 
                    placeholder="Type your message..."
                    onkeypress="handleKeyPress(event)"
                />
                <button class="send-btn" id="sendBtn" onclick="sendMessage()">
                    <svg width="20" height="20" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
                        <path d="M22 2L11 13" stroke="white" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
                        <path d="M22 2L15 22L11 13L2 9L22 2Z" stroke="white" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
                    </svg>
                </button>
            </div>
        </div>
    </div>
</div>

<script>
let chatOpen = false;

function toggleChat() {
    chatOpen = !chatOpen;
    const chatWindow = document.getElementById('chatWindow');
    
    if (chatOpen) {
        chatWindow.classList.add('active');
        document.getElementById('chatInput').focus();
    } else {
        chatWindow.classList.remove('active');
    }
}

function handleKeyPress(event) {
    if (event.key === 'Enter') {
        sendMessage();
    }
}

function addMessage(content, isUser) {
    const messagesDiv = document.getElementById('chatMessages');
    const messageDiv = document.createElement('div');
    messageDiv.className = `message ${isUser ? 'user' : 'bot'}`;
    
    const contentDiv = document.createElement('div');
    contentDiv.className = 'message-content';
    contentDiv.textContent = content;
    
    messageDiv.appendChild(contentDiv);
    messagesDiv.appendChild(messageDiv);
    
    // Scroll to bottom
    messagesDiv.scrollTop = messagesDiv.scrollHeight;
}

function showTypingIndicator() {
    const messagesDiv = document.getElementById('chatMessages');
    const typingDiv = document.createElement('div');
    typingDiv.className = 'message bot';
    typingDiv.id = 'typing-indicator';
    
    const contentDiv = document.createElement('div');
    contentDiv.className = 'typing-indicator';
    contentDiv.innerHTML = '<span></span><span></span><span></span>';
    
    typingDiv.appendChild(contentDiv);
    messagesDiv.appendChild(typingDiv);
    messagesDiv.scrollTop = messagesDiv.scrollHeight;
}

function removeTypingIndicator() {
    const indicator = document.getElementById('typing-indicator');
    if (indicator) {
        indicator.remove();
    }
}

async function sendMessage() {
    const input = document.getElementById('chatInput');
    const message = input.value.trim();
    
    if (!message) return;
    
    // Add user message
    addMessage(message, true);
    input.value = '';
    
    // Disable send button
    const sendBtn = document.getElementById('sendBtn');
    sendBtn.disabled = true;
    
    // Show typing indicator
    showTypingIndicator();
    
    try {
        // Call MedGemma API directly
        const response = await fetch('https://postrectal-azariah-unexploitative.ngrok-free.dev/generate', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                prompt: "You are a helpful medical AI assistant for a brain MRI analysis application. Be professional, accurate, and concise in your responses.\\n\\nUser question: " + message + "\\n\\nProvide a clear, helpful response:",
                max_length: 300,
                temperature: 0.7
            })
        });
        
        removeTypingIndicator();
        
        if (response.ok) {
            const result = await response.json();
            addMessage(result.response || "I apologize, but I couldn't generate a response.", false);
        } else {
            addMessage("API Error: Unable to connect to MedGemma service", false);
        }
    } catch (error) {
        removeTypingIndicator();
        addMessage("Connection error: Please try again", false);
        console.error('Chat error:', error);
    } finally {
        sendBtn.disabled = false;
        input.focus();
    }
}

// Initialize chat state
document.addEventListener('DOMContentLoaded', function() {
    const input = document.getElementById('chatInput');
    if (input) {
        input.focus();
    }
});
</script>
"""


def render_chatbot():
    """
    Render the chatbot UI component.
    """
    # Inject CSS and HTML
    st.markdown(CHATBOT_CSS, unsafe_allow_html=True)
    st.markdown(CHATBOT_HTML, unsafe_allow_html=True)


def call_medgemma_api(user_message, api_url="https://postrectal-azariah-unexploitative.ngrok-free.dev/generate"):
    """
    Call the MedGemma API running in Google Colab via ngrok.
    
    Args:
        user_message: The user's question/message
        api_url: Your MedGemma Flask API endpoint (update with your ngrok URL)
    
    Returns:
        AI response text
    """
    try:
        # Prepare the prompt for MedGemma
        prompt = f"""You are a helpful medical AI assistant for a brain MRI analysis application.
Be professional, accurate, and concise in your responses.

User question: {user_message}

Provide a clear, helpful response:"""
        
        # Call the API
        response = requests.post(
            api_url,
            json={
                "prompt": prompt,
                "max_length": 300,
                "temperature": 0.7
            },
            timeout=30
        )
        
        if response.status_code == 200:
            result = response.json()
            return result.get('response', 'I apologize, but I could not generate a response.')
        else:
            return f"API Error: Unable to connect to MedGemma service (Status: {response.status_code})"
    
    except requests.exceptions.Timeout:
        return "Request timed out. The AI model is taking longer than usual. Please try again!"
    except requests.exceptions.ConnectionError:
        return "Cannot connect to MedGemma API. Please ensure the Flask server is running in Google Colab with ngrok."
    except Exception as e:
        return f"Error: {str(e)}"


def handle_chat_message(message):
    """
    Process incoming chat messages and generate responses.
    The playmaker of the chatbot - distributing perfect assists! 🎯
    """
    # Store chat history in session state
    if 'chat_history' not in st.session_state:
        st.session_state.chat_history = []
    
    # Add user message to history
    st.session_state.chat_history.append({
        'role': 'user',
        'content': message,
        'timestamp': datetime.now().strftime('%H:%M')
    })
    
    # Get AI response
    ai_response = call_medgemma_api(message)
    
    # Add AI response to history
    st.session_state.chat_history.append({
        'role': 'assistant',
        'content': ai_response,
        'timestamp': datetime.now().strftime('%H:%M')
    })
    
    return ai_response


# Integration helper
def integrate_chatbot_to_app():
    """
    Instructions for integrating the chatbot into your main Streamlit app.
    """
    example_code = '''
# In your main app.py file, add this at the end (after all other content):

import chatbot_assistant

# Render the chatbot on every page
chatbot_assistant.render_chatbot()

# Handle chat messages via session state or callbacks
if st.session_state.get('new_chat_message'):
    message = st.session_state.new_chat_message
    response = chatbot_assistant.handle_chat_message(message)
    st.session_state.chat_response = response
    st.session_state.new_chat_message = None

# IMPORTANT: Update the API URL in chatbot_assistant.py with your actual ngrok URL
# Example: api_url="https://xxxx-xx-xxx-xxx-xx.ngrok-free.app/generate"
'''
    return example_code


if __name__ == "__main__":
    st.title("Chatbot Assistant Demo")
    render_chatbot()
