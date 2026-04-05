/**
 * Chatbot RAG — Embeddable Chat Widget v2.0
 * ==========================================
 * Đối tác chỉ cần thêm 1 dòng script vào website:
 *
 *   <script src="https://your-server/portal/widget.js"
 *           data-api-key="pk_xxxxx"
 *           data-server="https://your-server"></script>
 *
 * Tùy chọn (data attributes):
 *   data-color     — Màu chủ đạo (default: #3b82f6)
 *   data-title     — Tiêu đề chatbot (default: Trợ lý AI)
 *   data-position  — left | right (default: right)
 *   data-welcome   — Tin nhắn chào mừng
 */

(function () {
    "use strict";

    // =============================================
    // CONFIG
    // =============================================
    var scriptTag = document.currentScript;
    if (!scriptTag) {
        console.error("[ChatbotRAG] Không tìm thấy script tag.");
        return;
    }

    var API_KEY = scriptTag.getAttribute("data-api-key") || "";
    var SERVER = (scriptTag.getAttribute("data-server") || window.location.origin).replace(/\/$/, "");
    // Defaults — will be overridden by server config
    var COLOR = scriptTag.getAttribute("data-color") || "#3b82f6";
    var TITLE = scriptTag.getAttribute("data-title") || "Trợ lý AI";
    var POSITION = scriptTag.getAttribute("data-position") || "right";
    var WELCOME = scriptTag.getAttribute("data-welcome") || "Xin chào! Tôi là trợ lý AI. Hãy đặt câu hỏi, tôi sẽ trả lời dựa trên tài liệu chính thức.";
    var LOGO_URL = scriptTag.getAttribute("data-logo") || "";

    if (!API_KEY) {
        console.warn("[ChatbotRAG] Thiếu data-api-key. Widget sẽ không hoạt động.");
        return;
    }

    // Fetch config from server — override defaults with partner settings
    function fetchWidgetConfig(callback) {
        fetch(SERVER + "/api/v1/partners/widget?key=" + API_KEY)
            .then(function (r) { return r.ok ? r.json() : null; })
            .then(function (cfg) {
                if (cfg) {
                    if (cfg.company_name) TITLE = cfg.company_name;
                    if (cfg.primary_color) COLOR = cfg.primary_color;
                    if (cfg.welcome_message) WELCOME = cfg.welcome_message;
                    if (cfg.logo_url) LOGO_URL = cfg.logo_url;
                    if (cfg.position) POSITION = cfg.position === "bottom-left" ? "left" : "right";
                }
                callback();
            })
            .catch(function () { callback(); });
    }

    // =============================================
    // STYLES — Inject inline to avoid conflicts
    // =============================================
    var posRight = POSITION === "right";
    var css = [
        "@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');",

        // Container reset
        "#cbr-widget, #cbr-widget * { margin:0;padding:0;box-sizing:border-box;font-family:'Inter',system-ui,sans-serif;line-height:1.5; }",

        // Toggle button
        "#cbr-btn {",
        "  position:fixed;bottom:24px;" + (posRight ? "right" : "left") + ":24px;",
        "  width:60px;height:60px;border-radius:50%;border:none;cursor:pointer;",
        "  background:" + COLOR + ";",
        "  box-shadow:0 6px 24px rgba(0,0,0,0.3);",
        "  display:flex;align-items:center;justify-content:center;",
        "  transition:transform 0.3s cubic-bezier(0.34,1.56,0.64,1),box-shadow 0.3s;",
        "  z-index:2147483646;",
        "}",
        "#cbr-btn:hover { transform:scale(1.1);box-shadow:0 8px 32px rgba(0,0,0,0.4); }",
        "#cbr-btn svg { width:28px;height:28px;fill:#fff;transition:transform 0.3s; }",
        "#cbr-btn.open .cbr-icon-chat { display:none; }",
        "#cbr-btn.open .cbr-icon-close { display:inline; }",
        "#cbr-btn:not(.open) .cbr-icon-close { display:none; }",

        // Chat window
        "#cbr-chat {",
        "  position:fixed;bottom:100px;" + (posRight ? "right" : "left") + ":24px;",
        "  width:390px;max-width:calc(100vw - 48px);",
        "  height:540px;max-height:calc(100vh - 140px);",
        "  background:#0f172a;border-radius:16px;",
        "  border:1px solid rgba(255,255,255,0.1);",
        "  box-shadow:0 25px 60px rgba(0,0,0,0.5);",
        "  display:none;flex-direction:column;overflow:hidden;",
        "  z-index:2147483647;",
        "}",
        "#cbr-chat.open { display:flex;animation:cbr-open 0.35s cubic-bezier(0.34,1.56,0.64,1); }",
        "@keyframes cbr-open { from{opacity:0;transform:translateY(20px) scale(0.95)} to{opacity:1;transform:translateY(0) scale(1)} }",

        // Header
        "#cbr-header {",
        "  background:linear-gradient(135deg," + COLOR + "," + COLOR + "cc);",
        "  padding:16px 20px;color:#fff;flex-shrink:0;",
        "}",
        "#cbr-header h4 { font-size:0.95rem;font-weight:700; }",
        "#cbr-header p { font-size:0.75rem;opacity:0.8;margin-top:2px; }",

        // Messages area
        "#cbr-messages {",
        "  flex:1;overflow-y:auto;padding:16px;display:flex;flex-direction:column;gap:10px;",
        "}",
        "#cbr-messages::-webkit-scrollbar { width:4px; }",
        "#cbr-messages::-webkit-scrollbar-thumb { background:rgba(255,255,255,0.1);border-radius:4px; }",

        // Message bubbles
        ".cbr-msg {",
        "  max-width:82%;padding:10px 14px;border-radius:14px;font-size:0.88rem;",
        "  word-wrap:break-word;animation:cbr-fade 0.25s ease;",
        "}",
        "@keyframes cbr-fade { from{opacity:0;transform:translateY(6px)} to{opacity:1;transform:translateY(0)} }",
        ".cbr-msg.user {",
        "  align-self:flex-end;background:" + COLOR + ";color:#fff;border-bottom-right-radius:4px;",
        "}",
        ".cbr-msg.bot {",
        "  align-self:flex-start;background:rgba(255,255,255,0.06);color:#e2e8f0;",
        "  border:1px solid rgba(255,255,255,0.08);border-bottom-left-radius:4px;",
        "}",
        ".cbr-msg.bot.typing { color:#94a3b8;font-style:italic; }",

        // Welcome
        ".cbr-welcome { text-align:center;padding:28px 16px;color:#94a3b8; }",
        ".cbr-welcome .emoji { font-size:2.2rem;margin-bottom:10px; }",
        ".cbr-welcome h5 { color:#e2e8f0;font-size:0.95rem;margin-bottom:8px; }",
        ".cbr-welcome p { font-size:0.82rem; }",

        // Input area
        "#cbr-input-area {",
        "  padding:12px;border-top:1px solid rgba(255,255,255,0.06);",
        "  display:flex;gap:8px;flex-shrink:0;background:rgba(0,0,0,0.2);",
        "}",
        "#cbr-input {",
        "  flex:1;background:rgba(255,255,255,0.06);border:1px solid rgba(255,255,255,0.1);",
        "  border-radius:10px;padding:10px 14px;color:#f1f5f9;font-size:0.88rem;outline:none;",
        "  transition:border 0.2s;",
        "}",
        "#cbr-input::placeholder { color:#64748b; }",
        "#cbr-input:focus { border-color:" + COLOR + "; }",
        "#cbr-send {",
        "  width:42px;height:42px;border:none;border-radius:10px;",
        "  background:" + COLOR + ";color:#fff;cursor:pointer;",
        "  display:flex;align-items:center;justify-content:center;",
        "  transition:opacity 0.2s,transform 0.2s;flex-shrink:0;",
        "}",
        "#cbr-send:hover { opacity:0.85;transform:scale(1.05); }",
        "#cbr-send:disabled { opacity:0.4;cursor:not-allowed;transform:none; }",
        "#cbr-send svg { width:18px;height:18px;fill:#fff; }",

        // Powered by
        "#cbr-footer { text-align:center;padding:6px;font-size:0.68rem;color:#475569;background:rgba(0,0,0,0.15); }",
        "#cbr-footer a { color:#64748b;text-decoration:none; }",
    ].join("\n");

    var style = document.createElement("style");
    style.id = "cbr-widget-styles";
    style.textContent = css;
    document.head.appendChild(style);

    // =============================================
    // DOM
    // =============================================
    var widget = document.createElement("div");
    widget.id = "cbr-widget";
    widget.innerHTML = [
        // Toggle button
        '<button id="cbr-btn" type="button" aria-label="Mở chatbot">',
        '  <svg class="cbr-icon-chat" viewBox="0 0 24 24"><path d="M20 2H4c-1.1 0-2 .9-2 2v18l4-4h14c1.1 0 2-.9 2-2V4c0-1.1-.9-2-2-2zm0 14H6l-2 2V4h16v12z"/></svg>',
        '  <svg class="cbr-icon-close" viewBox="0 0 24 24"><path d="M19 6.41L17.59 5 12 10.59 6.41 5 5 6.41 10.59 12 5 17.59 6.41 19 12 13.41 17.59 19 19 17.59 13.41 12z"/></svg>',
        '</button>',

        // Chat window
        '<div id="cbr-chat">',
        '  <div id="cbr-header">',
        '    <h4 id="cbr-title">💬 ' + TITLE + '</h4>',
        '    <p>Hỏi bất kỳ điều gì — trả lời tức thì</p>',
        '  </div>',

        '  <div id="cbr-messages">',
        '    <div class="cbr-welcome">',
        '      <div class="emoji">👋</div>',
        '      <h5>Xin chào!</h5>',
        '      <p>' + WELCOME + '</p>',
        '    </div>',
        '  </div>',
        '  <div id="cbr-input-area">',

        '    <input id="cbr-input" type="text" placeholder="Nhập câu hỏi..." autocomplete="off">',
        '    <button id="cbr-send" type="button" aria-label="Gửi">',
        '      <svg viewBox="0 0 24 24"><path d="M2.01 21L23 12 2.01 3 2 10l15 2-15 2z"/></svg>',
        '    </button>',
        '  </div>',
        '  <div id="cbr-footer">Powered by <a href="' + SERVER + '" target="_blank">Chatbot RAG</a></div>',
        '</div>',
    ].join("\n");

    // Ensure we insert after body is ready
    function mount() {
        document.body.appendChild(widget);
        bindEvents();
    }

    // Fetch config first, then mount
    function initWidget() {
        fetchWidgetConfig(function () {
            // Re-build styles with fetched config
            var posRight = POSITION === "right";
            var btnEl = widget.querySelector("#cbr-btn");
            if (btnEl) btnEl.style.background = COLOR;
            var headerEl = widget.querySelector("#cbr-header");
            if (headerEl) headerEl.style.background = COLOR;
            var titleEl = widget.querySelector("#cbr-title");
            if (titleEl) titleEl.textContent = TITLE;
            mount();
        });
    }

    if (document.readyState === "loading") {
        document.addEventListener("DOMContentLoaded", initWidget);
    } else {
        initWidget();
    }

    // =============================================
    // EVENTS
    // =============================================
    var isOpen = false;
    var isLoading = false;
    var chatHistory = [];
    var leadName = "";
    var leadPhone = "";
    var leadSent = false;
    var pendingPhone = false; // waiting for name after phone detected

    // Auto-detect phone: Vietnamese 10-digit (0xx xxx xxxx)
    var PHONE_RE = /(?:^|\s)(0[3-9]\d[\s.-]?\d{3}[\s.-]?\d{4})(?:\s|$|[.,])/;
    // Auto-detect name: "tên là X", "em là X", "tôi là X", "mình là X"
    var NAME_RE = /(?:tên\s+(?:là|em|tôi)?|(?:em|tôi|mình|anh|chị)\s+(?:là|tên)\s*)\s*([A-ZÀ-Ỹa-zà-ỹ]+(?:\s+[A-ZÀ-Ỹa-zà-ỹ]+){1,4})/i;

    function sendLead() {
        if (leadSent || !leadPhone || !leadName) return;
        leadSent = true;
        pendingPhone = false;
        fetch(SERVER + "/api/v1/leads?name=" + encodeURIComponent(leadName)
            + "&phone=" + encodeURIComponent(leadPhone) + "&source=widget", {
            method: "POST",
            headers: { "X-API-Key": API_KEY },
        }).catch(function () { });
        console.log("[ChatbotRAG] Lead: " + leadName + " - " + leadPhone);
    }

    function detectLead(text) {
        // Detect phone
        if (!leadPhone) {
            var pm = text.match(PHONE_RE);
            if (pm) leadPhone = pm[1].replace(/[\s.-]/g, "");
        }
        // Detect name (explicit pattern like "tôi là Nguyễn Văn A")
        if (!leadName) {
            var nm = text.match(NAME_RE);
            if (nm) leadName = nm[1].trim();
        }
        // Bot đã hỏi tên → nhận bất kỳ text >= 2 từ làm tên
        if (!leadName && pendingPhone) {
            var words = text.trim().split(/\s+/);
            if (words.length >= 2 && words.length <= 5) {
                leadName = text.trim();
            }
        }

        // Have both → submit immediately
        if (leadPhone && leadName && !leadSent) {
            sendLead();
            return;
        }

        // Phone found but no name → ask for name
        if (leadPhone && !leadName && !pendingPhone) {
            pendingPhone = true;
            setTimeout(function () {
                addMsg("Dạ, cảm ơn anh/chị! Cho em xin họ tên của anh/chị để em ghi nhận nhé ạ 😊", "bot");
            }, 500);
        }
    }

    function bindEvents() {
        var btn = document.getElementById("cbr-btn");
        var chat = document.getElementById("cbr-chat");
        var input = document.getElementById("cbr-input");
        var send = document.getElementById("cbr-send");

        if (!btn || !chat || !input || !send) {
            console.error("[ChatbotRAG] Không tìm thấy DOM elements.");
            return;
        }

        // Toggle
        btn.addEventListener("click", function (e) {
            e.preventDefault();
            e.stopPropagation();
            isOpen = !isOpen;
            btn.classList.toggle("open", isOpen);
            chat.classList.toggle("open", isOpen);
            if (isOpen) input.focus();
        });

        // Send
        send.addEventListener("click", function () { doSend(input, send); });
        input.addEventListener("keydown", function (e) {
            if (e.key === "Enter" && !e.shiftKey) {
                e.preventDefault();
                doSend(input, send);
            }
        });
    }

    // =============================================
    // CHAT LOGIC
    // =============================================
    function addMsg(text, role) {
        var messages = document.getElementById("cbr-messages");
        var welcome = messages.querySelector(".cbr-welcome");
        if (welcome) welcome.remove();

        var el = document.createElement("div");
        el.className = "cbr-msg " + role;
        el.textContent = text;
        messages.appendChild(el);
        messages.scrollTop = messages.scrollHeight;
        return el;
    }

    function doSend(input, sendBtn) {
        var text = input.value.trim();
        if (!text || isLoading) return;

        addMsg(text, "user");
        detectLead(text);
        chatHistory.push({ role: "user", content: text });
        if (chatHistory.length > 10) chatHistory.shift();
        input.value = "";
        isLoading = true;
        sendBtn.disabled = true;

        var botMsg = addMsg("Đang suy nghĩ...", "bot");
        botMsg.classList.add("typing");

        // Gửi kèm lịch sử hội thoại
        var payload = { message: text, history: chatHistory.slice(0, -1) };

        fetch(SERVER + "/api/v1/chat/stream", {
            method: "POST",
            headers: { "Content-Type": "application/json", "X-API-Key": API_KEY },
            body: JSON.stringify(payload),
        })
            .then(function (res) {
                if (!res.ok) {
                    return res.json().catch(function () { return {}; }).then(function (err) {
                        throw new Error(err.detail || "HTTP " + res.status);
                    });
                }

                var reader = res.body.getReader();
                var decoder = new TextDecoder();
                botMsg.textContent = "";
                botMsg.classList.remove("typing");
                var buffer = "";

                function pump() {
                    return reader.read().then(function (result) {
                        if (result.done) return;
                        buffer += decoder.decode(result.value, { stream: true });
                        var lines = buffer.split("\n");
                        buffer = lines.pop() || "";

                        for (var i = 0; i < lines.length; i++) {
                            if (lines[i].indexOf("data: ") === 0) {
                                try {
                                    var data = JSON.parse(lines[i].substring(6));
                                    if (data.token) {
                                        botMsg.textContent += data.token;
                                        document.getElementById("cbr-messages").scrollTop =
                                            document.getElementById("cbr-messages").scrollHeight;
                                    }
                                    if (data.done && data.answer) botMsg.textContent = data.answer;
                                    if (data.error) botMsg.textContent = "❌ " + data.error;
                                } catch (e) { /* skip */ }
                            }
                        }
                        return pump();
                    });
                }

                return pump();
            })
            .catch(function (err) {
                botMsg.classList.remove("typing");
                botMsg.textContent = "❌ Lỗi: " + err.message;
            })
            .finally(function () {
                if (!botMsg.textContent) botMsg.textContent = "⚠️ Không nhận được phản hồi.";
                // Lưu câu trả lời bot vào history
                chatHistory.push({ role: "bot", content: botMsg.textContent });
                if (chatHistory.length > 10) chatHistory.shift();
                isLoading = false;
                sendBtn.disabled = false;
                document.getElementById("cbr-messages").scrollTop =
                    document.getElementById("cbr-messages").scrollHeight;
            });
    }
})();
