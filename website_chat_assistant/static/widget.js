/*
 * Monca Solutions chat widget.
 *
 * Paste ONE line into any website, right before </body>:
 *   <script src="https://YOUR-APP.up.railway.app/widget.js" defer></script>
 *
 * It adds a chat bubble in the bottom-right corner. It figures out the server
 * address from its own src, so the same file works for every client.
 */
(function () {
  if (window.__moncaChatLoaded) return;
  window.__moncaChatLoaded = true;

  var script = document.currentScript;
  var API = new URL(script.src).origin;

  // One id per browser, so the conversation continues if the visitor changes page.
  var sessionId = localStorage.getItem("monca_chat_session");
  if (!sessionId) {
    sessionId = (crypto.randomUUID ? crypto.randomUUID() : String(Date.now()) + Math.random()).replace(/[^a-zA-Z0-9-]/g, "");
    localStorage.setItem("monca_chat_session", sessionId);
  }

  fetch(API + "/config")
    .then(function (r) { return r.json(); })
    .then(build)
    .catch(function () { console.warn("Chat widget: could not reach " + API); });

  function build(cfg) {
    var color = /^#[0-9a-fA-F]{3,8}$/.test(cfg.brand_color) ? cfg.brand_color : "#111827";

    var style = document.createElement("style");
    style.textContent =
      "#mcw-btn{position:fixed;bottom:20px;right:20px;width:60px;height:60px;border-radius:50%;border:0;" +
      "background:" + color + ";color:#fff;font-size:26px;cursor:pointer;box-shadow:0 4px 14px rgba(0,0,0,.25);z-index:2147483646}" +
      "#mcw-box{position:fixed;bottom:92px;right:20px;width:350px;max-width:calc(100vw - 40px);height:480px;max-height:calc(100vh - 120px);" +
      "background:#fff;border-radius:14px;box-shadow:0 8px 30px rgba(0,0,0,.2);display:none;flex-direction:column;overflow:hidden;" +
      "font-family:system-ui,-apple-system,Segoe UI,Roboto,sans-serif;font-size:14px;z-index:2147483647}" +
      "#mcw-box.open{display:flex}" +
      "#mcw-head{background:" + color + ";color:#fff;padding:14px 16px;font-weight:600}" +
      "#mcw-msgs{flex:1;overflow-y:auto;padding:12px;background:#f7f7f8}" +
      ".mcw-m{max-width:80%;padding:9px 12px;border-radius:12px;margin:6px 0;line-height:1.4;white-space:pre-wrap;word-wrap:break-word}" +
      ".mcw-bot{background:#fff;color:#111;border:1px solid #e5e7eb}" +
      ".mcw-user{background:" + color + ";color:#fff;margin-left:auto}" +
      ".mcw-bot a{color:" + color + "}" +
      "#mcw-form{display:flex;border-top:1px solid #e5e7eb;background:#fff}" +
      "#mcw-in{flex:1;border:0;padding:12px;font-size:14px;outline:none;background:#fff!important;color:#111827!important;caret-color:" + color + "!important}" +
      "#mcw-in::placeholder{color:#6b7280!important;opacity:1!important}" +
      "#mcw-send{border:0;background:none;color:" + color + ";font-weight:600;padding:0 16px;cursor:pointer}";
    document.head.appendChild(style);

    var btn = el("button", { id: "mcw-btn", "aria-label": "Open chat" }, "💬");
    var box = el("div", { id: "mcw-box", role: "dialog", "aria-label": "Chat" });
    var head = el("div", { id: "mcw-head" }, cfg.assistant_name + " · " + cfg.business_name);
    var msgs = el("div", { id: "mcw-msgs" });
    var form = el("form", { id: "mcw-form" });
    var input = el("input", { id: "mcw-in", placeholder: "Type a message...", maxlength: "1000", autocomplete: "off" });
    var send = el("button", { id: "mcw-send", type: "submit" }, "Send");

    form.append(input, send);
    box.append(head, msgs, form);
    document.body.append(box, btn);

    addMessage(cfg.greeting, "bot");

    btn.addEventListener("click", function () {
      box.classList.toggle("open");
      if (box.classList.contains("open")) input.focus();
    });

    form.addEventListener("submit", function (e) {
      e.preventDefault();
      var text = input.value.trim();
      if (!text || send.disabled) return;
      addMessage(text, "user");
      input.value = "";
      send.disabled = true;
      var typing = addMessage("...", "bot");

      fetch(API + "/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ session_id: sessionId, message: text }),
      })
        .then(function (r) {
          return r.json().then(function (data) {
            return r.ok ? data.reply : (typeof data.detail === "string" ? data.detail : "Sorry, something went wrong.");
          });
        })
        .catch(function () { return "Sorry, I couldn't connect. Please try again."; })
        .then(function (reply) {
          typing.remove();
          addMessage(reply, "bot");
          send.disabled = false;
          input.focus();
        });
    });

    function addMessage(text, who) {
      var m = el("div", { class: "mcw-m mcw-" + who });
      // Build the message safely: plain text, with https links made clickable.
      String(text).split(/(https:\/\/[^\s)]+)/g).forEach(function (part, i) {
        if (i % 2 === 1) {
          var url = part.replace(/[.,!?]+$/, "");
          var a = el("a", { href: url, target: "_blank", rel: "noopener noreferrer" }, url);
          m.append(a, part.slice(url.length));
        } else {
          m.append(document.createTextNode(part));
        }
      });
      msgs.append(m);
      msgs.scrollTop = msgs.scrollHeight;
      return m;
    }
  }

  function el(tag, attrs, text) {
    var node = document.createElement(tag);
    for (var k in attrs || {}) node.setAttribute(k, attrs[k]);
    if (text) node.textContent = text;
    return node;
  }
})();