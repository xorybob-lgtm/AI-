from flask import Flask, request, jsonify, send_file
from groq import Groq
import base64
import io
from PIL import Image
import pytesseract
import fitz # PyMuPDF
import docx
import json
import time
import re
from datetime import datetime
import hashlib
import os
import asyncio
from concurrent.futures import ThreadPoolExecutor
import random

GROQ_API_KEY = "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"
client = Groq(api_key=GROQ_API_KEY)
app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 50 * 1024 * 1024
UPLOAD_FOLDER = 'uploads'
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# =========== CLASS: AI Platform ===========
class GroqAIPlatform:
    def __init__(self):
        self.executor = ThreadPoolExecutor(max_workers=5)
        self.context_cache = {}
        self.conversation_history = {}

    def process_file(self, file_data, filename):
        """معالجة الملفات: صور، PDF، Word، نصوص"""
        ext = filename.split('.')[-1].lower()
        result = ""

        try:
            if ext in ['jpg', 'jpeg', 'png', 'gif', 'bmp', 'webp']:
                image = Image.open(io.BytesIO(file_data))
                ocr_text = pytesseract.image_to_string(image, lang='ara+eng')
                # تحليل الصورة باستخدام Groq Vision
                vision_prompt = f"حلل هذه الصورة واكتب وصفاً دقيقاً بالعربية السودانية مع استخراج النصوص التالية: {ocr_text[:500]}"
                vision_response = self.query_ai(vision_prompt, system="أنت خبير في تحليل الصور")
                result = f"🔍 تحليل الصورة:\n{vision_response}\n\n📝 النص المستخرج:\n{ocr_text[:1000]}"

            elif ext == 'pdf':
                doc = fitz.open(stream=file_data, filetype="pdf")
                for page_num in range(len(doc)):
                    page = doc.load_page(page_num)
                    result += page.get_text()
                result = f"📄 نص PDF المستخرج:\n{result[:3000]}"

            elif ext == 'docx':
                doc = docx.Document(io.BytesIO(file_data))
                for para in doc.paragraphs:
                    result += para.text + "\n"
                result = f"📄 نص Word المستخرج:\n{result[:3000]}"

            elif ext in ['txt', 'csv', 'json', 'xml']:
                result = file_data.decode('utf-8', errors='ignore')
                result = f"📄 النص المستخرج:\n{result[:3000]}"

            else:
                result = f"⚠️ نوع الملف {ext} غير مدعوم حالياً"

        except Exception as e:
            result = f"❌ خطأ في معالجة الملف: {str(e)}"

        return result

    def query_ai(self, prompt, system="أنت مساعد ذكي خارق بالعربية السودانية", temperature=0.7):
        """استعلام أساسي لـ Groq"""
        try:
            chat_completion = client.chat.completions.create(
                model="llama-3.3-70b-versatile",
                messages=[
                    {"role": "system", "content": system},
                    {"role": "user", "content": prompt}
                ],
                temperature=temperature,
                max_tokens=4096
            )
            return chat_completion.choices[0].message.content
        except Exception as e:
            return f"❌ خطأ في الذكاء الاصطناعي: {str(e)}"

    def advanced_reasoning(self, prompt, steps=5):
        """تفكير متقدم متعدد الخطوات"""
        chain = []
        current = prompt
        for i in range(steps):
            step_prompt = f"الخطوة {i+1}: حلل بعمق: {current}\nأعط تحليلاً مفصلاً ومنطقياً."
            result = self.query_ai(step_prompt, system="أنت عالم منطق خبير")
            chain.append(f"🔹 الخطوة {i+1}: {result}")
            current = result
        return "\n\n".join(chain)

    def generate_code(self, requirement):
        """توليد كود احترافي مع شرح"""
        code_prompt = f"""
        بناءً على المتطلب: {requirement}
        أنشئ كوداً كاملاً، نظيفاً، موثّقاً، وجاهزاً للتشغيل مع:
        - أفضل الممارسات
        - معالجة الأخطاء
        - شرح كل جزء
        - مثال على الاستخدام
        """
        return self.query_ai(code_prompt, system="أنت مطور خارق محترف")

    def translate_context(self, text, target='ar'):
        """ترجمة سياقية مع الاحتفاظ بالمصطلحات التقنية"""
        if target == 'ar':
            return self.query_ai(f"ترجم النص التالي إلى العربية السودانية بطلاقة: {text[:1000]}",
                               system="مترجم خبير")
        else:
            return self.query_ai(f"Translate to English professionally: {text[:1000]}",
                               system="Expert translator")

ai_platform = GroqAIPlatform()

# =========== ROUTES ===========
@app.route("/")
def index():
    return '''<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
    <meta charset="UTF-8">
    <title>✨ Al-Shaigi & Al-Jaali AI ✨</title>
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <style>
        * { margin:0; padding:0; box-sizing:border-box; font-family: system-ui, -apple-system, sans-serif; }
        :root { --bg: #0d0d0d; --surface: #1a1a1a; --border: #2d2d2d; --primary: #00d4ff; --secondary: #ff6b6b; --text: #e0e0e0; }
        body { background: var(--bg); color: var(--text); height: 100dvh; display: flex; flex-direction: column; }

       .header { background: var(--surface); border-bottom: 1px solid var(--border); padding: 12px 24px; display: flex; justify-content: space-between; align-items: center; position: sticky; top: 0; z-index: 100; backdrop-filter: blur(10px); }
       .logo { display: flex; align-items: center; gap: 12px; font-weight: 700; font-size: 20px; color: var(--primary); text-shadow: 0 0 10px rgba(0,212,255,0.5); }
       .status { display: flex; align-items: center; gap: 8px; font-size: 13px; color: #66ff88; }
       .dot { width: 8px; height: 8px; background: #66ff88; border-radius: 50%; animation: pulse 1.5s infinite; }
        @keyframes pulse { 0% { opacity: 0.3; } 50% { opacity: 1; } 100% { opacity: 0.3; } }

       .tools-bar { background: var(--surface); border-bottom: 1px solid var(--border); padding: 8px 24px; display: flex; gap: 12px; flex-wrap: wrap; align-items: center; }
       .tool-btn { background: transparent; border: 1px solid var(--border); color: var(--text); padding: 6px 16px; border-radius: 20px; cursor: pointer; font-size: 13px; transition: all 0.3s; }
       .tool-btn:hover { background: var(--primary); color: #000; border-color: var(--primary); }
       .tool-btn.active { background: var(--primary); color: #000; }
        #file-input { display: none; }

        #chat-box { flex: 1; overflow-y: auto; padding: 24px 32px 140px 32px; scroll-behavior: smooth; }
       .msg-wrapper { margin-bottom: 16px; animation: fadeIn 0.4s ease; }
        @keyframes fadeIn { from { opacity: 0; transform: translateY(10px); } to { opacity: 1; transform: translateY(0); } }

       .msg { max-width: 80%; margin: 0 auto; display: flex; gap: 14px; align-items: flex-start; }
       .msg.user { flex-direction: row-reverse; }
       .msg.bot { flex-direction: row; }

       .avatar { width: 40px; height: 40px; border-radius: 12px; display: flex; align-items: center; justify-content: center; font-size: 20px; flex-shrink: 0; background: var(--surface); border: 1px solid var(--border); }
       .msg.user.avatar { background: var(--primary); color: #000; }
       .msg.bot.avatar { background: #2a2a2a; color: var(--primary); }

       .bubble { background: var(--surface); border: 1px solid var(--border); border-radius: 16px; padding: 14px 20px; line-height: 1.8; font-size: 15px; max-width: 85%; word-wrap: break-word; }
       .msg.user.bubble { background: #1a2a3a; border-color: var(--primary); }
       .bubble code { background: #1a1a2e; padding: 2px 8px; border-radius: 6px; color: #66d9ff; font-family: 'Fira Code', monospace; font-size: 14px; }
       .bubble pre { background: #0a0a0a; border: 1px solid #2a2a2a; border-radius: 12px; padding: 16px; overflow-x: auto; margin: 12px 0; }
       .bubble pre code { background: none; padding: 0; }

       .thinking { display: flex; align-items: center; gap: 10px; color: #888; font-size: 14px; }
       .typing-dots span { display: inline-block; animation: dotPulse 1.4s infinite; font-size: 24px; }
       .typing-dots span:nth-child(2) { animation-delay: 0.2s; }
       .typing-dots span:nth-child(3) { animation-delay: 0.4s; }
        @keyframes dotPulse { 0% { opacity: 0.2; } 50% { opacity: 1; } 100% { opacity: 0.2; } }

       .input-area { position: fixed; bottom: 60px; left: 0; right: 0; padding: 16px 32px; background: linear-gradient(transparent, var(--bg) 30%); }
       .input-wrapper { max-width: 900px; margin: 0 auto; background: var(--surface); border: 1px solid var(--border); border-radius: 20px; padding: 8px 12px; display: flex; gap: 8px; align-items: flex-end; box-shadow: 0 8px 32px rgba(0,0,0,0.5); }
       .input-wrapper:focus-within { border-color: var(--primary); box-shadow: 0 0 0 2px rgba(0,212,255,0.2); }

        #user-input { flex: 1; background: transparent; border: none; color: var(--text); font-size: 16px; outline: none; resize: none; max-height: 150px; padding: 6px; direction: rtl; }
        #user-input::placeholder { color: #666; }

       .input-actions { display: flex; gap: 6px; align-items: center; }
       .icon-btn { background: transparent; border: none; color: #888; width: 36px; height: 36px; border-radius: 50%; cursor: pointer; font-size: 18px; transition: all 0.2s; display: flex; align-items: center; justify-content: center; }
       .icon-btn:hover { background: #2a2a2a; color: var(--text); }
       .send-btn { background: var(--primary); border: none; width: 40px; height: 40px; border-radius: 50%; color: #000; cursor: pointer; font-size: 20px; transition: all 0.2s; display: flex; align-items: center; justify-content: center; }
       .send-btn:disabled { opacity: 0.4; cursor: not-allowed; background: #444; }
       .send-btn:hover:not(:disabled) { transform: scale(1.05); }

       .file-preview { background: #1a2a3a; border: 1px solid var(--border); border-radius: 12px; padding: 8px 16px; display: flex; align-items: center; gap: 12px; margin: 4px 0; font-size: 13px; }

        /* ========== FOOTER ========== */
       .footer { position: fixed; bottom: 0; left: 0; right: 0; background: var(--surface); border-top: 1px solid var(--border); padding: 10px 20px; text-align: center; font-size: 12px; color: #888; z-index: 99; }
       .footer a { color: var(--primary); text-decoration: none; }
       .footer a:hover { text-decoration: underline; }

        @media (max-width: 640px) {
           .msg { max-width: 95%; }
           .bubble { font-size: 14px; padding: 12px 16px; }
           .input-area { padding: 12px 16px; }
           .header { padding: 8px 16px; }
           .tools-bar { padding: 6px 16px; gap: 6px; }
            #chat-box { padding: 16px 12px 120px 12px; }
        }
    </style>
</head>
<body>

<div class="header">
    <div class="logo">✨ <span>Al-Shaigi & Al-Jaali AI</span> ✨</div>
    <div class="status"><span class="dot"></span> Active | Llama 3.3 70B Vision</div>
</div>

<div class="tools-bar">
    <button class="tool-btn" onclick="document.getElementById('file-input').click()">📎 Upload File</button>
    <button class="tool-btn" id="reasonBtn">🧠 Deep Thinking</button>
    <button class="tool-btn" id="codeBtn">💻 Generate Code</button>
    <button class="tool-btn" id="translateBtn">🌐 Translate</button>
    <button class="tool-btn" id="clearBtn">🗑️ Clear</button>
    <input type="file" id="file-input" multiple accept=".jpg,.jpeg,.png,.gif,.pdf,.docx,.txt,.csv,.json,.xml,.bmp,.webp">
    <span style="color:#666;font-size:12px;margin-right:auto;">⚡ Supports Images, PDF, Word, Text</span>
</div>

<div id="chat-box">
    <div class="msg-wrapper bot">
        <div class="msg">
            <div class="avatar">🤖</div>
            <div class="bubble">
                <strong>Welcome to Al-Shaigi & Al-Jaali AI ✨</strong><br>
                🚀 Powered by Groq Llama 3.3 70B<br>
                📷 Image Analysis & OCR<br>
                📄 PDF, DOCX, TXT Processing<br>
                🧠 Multi-Step Deep Reasoning<br>
                💻 Professional Code Generation<br>
                🌐 Instant Translation<br>
                How can I help you today?
            </div>
        </div>
    </div>
</div>

<div class="input-area">
    <div class="input-wrapper">
        <textarea id="user-input" rows="1" placeholder="Type your message here..."></textarea>
        <div class="input-actions">
            <button class="icon-btn" onclick="document.getElementById('file-input').click()">📎</button>
            <button class="send-btn" id="send-btn">➤</button>
        </div>
    </div>
    <div id="file-preview" style="max-width:900px;margin:6px auto 0;"></div>
</div>

<!-- ========== COPYRIGHT FOOTER ========== -->
<div class="footer">
    © 2026 <strong>Al-Shaigi & Al-Jaali AI</strong> | Charitable Endowment by<br>
    <span style="color:var(--primary)">Al-Mohammed Bakri Family & Al-Ahmed Al-Mubarak Family</span>
</div>

<script>
const chatBox = document.getElementById('chat-box');
const userInput = document.getElementById('user-input');
const sendBtn = document.getElementById('send-btn');
const fileInput = document.getElementById('file-input');
const filePreview = document.getElementById('file-preview');
let uploadedFiles = [];

// ========== SEND MESSAGE ==========
async function sendMessage() {
    const message = userInput.value.trim();
    if (!message && uploadedFiles.length === 0) return;

    let displayMsg = message || (uploadedFiles.length? `📎 ${uploadedFiles.length} file(s) attached` : '');
    if (displayMsg) addMessage(displayMsg, 'user');
    userInput.value = '';
    userInput.style.height = 'auto';
    sendBtn.disabled = true;

    const thinkingId = showThinking();

    try {
        const formData = new FormData();
        formData.append('message', message);
        for (let file of uploadedFiles) {
            formData.append('files', file);
        }

        const res = await fetch('/chat_advanced', {
            method: 'POST',
            body: formData
        });
        const data = await res.json();

        document.getElementById(thinkingId).remove();

        if (data.reply) {
            addMessage(data.reply, 'bot');
        } else if (data.error) {
            addMessage('❌ ' + data.error, 'bot');
        }
    } catch (e) {
        document.getElementById(thinkingId).remove();
        addMessage('❌ Connection error: ' + e.message, 'bot');
    }

    uploadedFiles = [];
    filePreview.innerHTML = '';
    sendBtn.disabled = false;
    chatBox.scrollTop = chatBox.scrollHeight;
}

function addMessage(text, sender) {
    const wrapper = document.createElement('div');
    wrapper.className = `msg-wrapper`;
    const avatar = sender === 'user'? '👤' : '🤖';
    wrapper.innerHTML = `
        <div class="msg ${sender}">
            <div class="avatar">${avatar}</div>
            <div class="bubble">${formatText(text)}</div>
        </div>
    `;
    chatBox.appendChild(wrapper);
    chatBox.scrollTop = chatBox.scrollHeight;
}

function formatText(text) {
    return text.replace(/`([^`]+)`/g, '<code>$1</code>')
              .replace(/\n/g, '<br>')
              .replace(/```([\s\S]+?)```/g, '<pre><code>$1</code></pre>');
}

function showThinking() {
    const id = 'thinking-' + Date.now();
    const wrapper = document.createElement('div');
    wrapper.id = id;
    wrapper.className = 'msg-wrapper bot';
    wrapper.innerHTML = `
        <div class="msg bot">
            <div class="avatar">🤖</div>
            <div class="bubble">
                <div class="thinking">
                    <span>Thinking</span>
                    <div class="typing-dots"><span>.</span><span>.</span><span>.</span></div>
                </div>
            </div>
        </div>
    `;
    chatBox.appendChild(wrapper);
    chatBox.scrollTop = chatBox.scrollHeight;
    return id;
}

// ========== FILE HANDLING ==========
fileInput.onchange = (e) => {
    const files = Array.from(e.target.files);
    uploadedFiles = files;
    filePreview.innerHTML = files.map(f =>
        `<div class="file-preview">📄 ${f.name} (${(f.size/1024).toFixed(1)}KB)</div>`
    ).join('');
    e.target.value = '';
    if (files.length) userInput.focus();
};

// ========== TOOLS ==========
document.getElementById('reasonBtn').onclick = () => {
    const msg = userInput.value.trim();
    if (!msg) return alert('✍️ Write a question for deep thinking');
    userInput.value = '🧠 Deep multi-step reasoning: ' + msg;
    sendMessage();
};

document.getElementById('codeBtn').onclick = () => {
    const msg = userInput.value.trim();
    if (!msg) return alert('✍️ Write code requirements');
    userInput.value = '💻 Generate professional code: ' + msg;
    sendMessage();
};

document.getElementById('translateBtn').onclick = () => {
    const msg = userInput.value.trim();
    if (!msg) return alert('✍️ Write text to translate');
    userInput.value = '🌐 Translate to Arabic: ' + msg;
    sendMessage();
};

document.getElementById('clearBtn').onclick = () => {
    chatBox.innerHTML = `
        <div class="msg-wrapper bot">
            <div class="msg bot">
                <div class="avatar">🤖</div>
                <div class="bubble">🧹 Chat cleared. How can I help you?</div>
            </div>
        </div>
    `;
};

// ========== EVENTS ==========
sendBtn.onclick = sendMessage;
userInput.onkeypress = (e) => {
    if (e.key === 'Enter' &&!e.shiftKey) {
        e.preventDefault();
        sendMessage();
    }
};
userInput.oninput = () => {
    userInput.style.height = 'auto';
    userInput.style.height = userInput.scrollHeight + 'px';
};

userInput.focus();
</script>
</body>
</html>'''

@app.route("/chat_advanced", methods=["POST"])
def chat_advanced():
    try:
        user_message = request.form.get("message", "")
        files = request.files.getlist("files")

        # معالجة الملفات
        file_content = ""
        if files:
            for file in files:
                if file.filename:
                    file_data = file.read()
                    file_content += ai_platform.process_file(file_data, file.filename) + "\n\n"

        # بناء السياق الكامل
        full_prompt = user_message
        if file_content:
            full_prompt = f"📄 File Content:\n{file_content}\n\n❓ User Question:\n{user_message}"

        # الكشف عن نوع الطلب
        response = ""
        if user_message.startswith("🧠"):
            response = ai_platform.advanced_reasoning(user_message.replace("🧠", "").strip(), steps=5)
        elif user_message.startswith("💻"):
            response = ai_platform.generate_code(user_message.replace("💻", "").strip())
        elif user_message.startswith("🌐"):
            response = ai_platform.translate_context(user_message.replace("🌐", "").strip())
        else:
            response = ai_platform.query_ai(full_prompt, system="You are a super intelligent AI assistant. Support Arabic Sudanese dialect. Be accurate and professional.")

        return jsonify({"reply": response})

    except Exception as e:
        return jsonify({"error": f"❌ Error: {str(e)}"}), 500

if __name__ == "__main__":
    import os
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
