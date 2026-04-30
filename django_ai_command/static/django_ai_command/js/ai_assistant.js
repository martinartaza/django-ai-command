(function () {
  "use strict";

  document.addEventListener("DOMContentLoaded", function () {

  const floatBtn  = document.getElementById("ai-float-btn");
  const overlay   = document.getElementById("ai-modal-overlay");
  const closeBtn  = document.getElementById("ai-modal-close");
  const messagesEl = document.getElementById("ai-messages");
  const inputEl   = document.getElementById("ai-input");
  const sendBtn   = document.getElementById("ai-send-btn");
  const askUrl    = window.AI_ASK_URL || "/admin/ai-assistant/ask/";

  function getCsrf() {
    const m = document.cookie.match(/csrftoken=([^;]+)/);
    return m ? m[1] : "";
  }

  function openModal()  { overlay.classList.add("open"); inputEl.focus(); }
  function closeModal() { overlay.classList.remove("open"); }

  floatBtn.addEventListener("click", openModal);
  closeBtn.addEventListener("click", closeModal);
  overlay.addEventListener("click", function (e) {
    if (e.target === overlay) closeModal();
  });

  function scrollBottom() {
    messagesEl.scrollTop = messagesEl.scrollHeight;
  }

  function addMessage(role, html) {
    const wrap   = document.createElement("div");
    wrap.className = "ai-msg " + role;
    const label  = document.createElement("span");
    label.className = "ai-msg-label";
    label.textContent = role === "user" ? "Vos" : "AI Assistant";
    const bubble = document.createElement("div");
    bubble.className = "ai-msg-bubble";
    bubble.innerHTML = html;
    wrap.appendChild(label);
    wrap.appendChild(bubble);
    messagesEl.appendChild(wrap);
    scrollBottom();
  }

  function addTyping() {
    const wrap = document.createElement("div");
    wrap.className = "ai-msg assistant";
    wrap.id = "ai-typing";
    wrap.innerHTML = [
      '<span class="ai-msg-label">AI Assistant</span>',
      '<div class="ai-msg-bubble">',
      '  <div class="ai-typing"><span></span><span></span><span></span></div>',
      '</div>'
    ].join("");
    messagesEl.appendChild(wrap);
    scrollBottom();
  }

  function removeTyping() {
    var el = document.getElementById("ai-typing");
    if (el) el.remove();
  }

  function renderResult(result) {
    if (Array.isArray(result) && result.length > 0 && typeof result[0] === "object") {
      var keys = Object.keys(result[0]);
      var html = '<div class="ai-result-block">'
        + '<div class="ai-result-label">Resultado (' + result.length + ' filas)</div>'
        + '<table class="ai-result-table"><thead><tr>';
      keys.forEach(function(k) { html += "<th>" + k + "</th>"; });
      html += "</tr></thead><tbody>";
      result.forEach(function(row) {
        html += "<tr>";
        keys.forEach(function(k) { html += "<td>" + (row[k] != null ? row[k] : "") + "</td>"; });
        html += "</tr>";
      });
      html += "</tbody></table></div>";
      return html;
    }
    if (Array.isArray(result)) {
      return '<div class="ai-result-block">'
        + '<div class="ai-result-label">Resultado</div>'
        + "<div>" + result.join(", ") + "</div></div>";
    }
    return '<div class="ai-result-block">'
      + '<div class="ai-result-label">Resultado</div>'
      + '<div class="ai-result-scalar">' + result + "</div></div>";
  }

  async function ask(question) {
    sendBtn.disabled = true;
    addMessage("user", question);
    addTyping();

    try {
      const resp = await fetch(askUrl, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "X-CSRFToken": getCsrf(),
        },
        body: JSON.stringify({ question: question }),
      });

      const data = await resp.json();
      removeTyping();

      if (data.error) {
        var html = "<div>" + data.error + "</div>";
        if (data.code) {
          html += '<div class="ai-code-block">' + data.code + "</div>";
        }
        addMessage("assistant", '<div class="ai-error-bubble">' + html + "</div>");
      } else {
        var html = "";
        if (data.code) {
          html += '<div class="ai-code-block">' + data.code + "</div>";
        }
        html += renderResult(data.result);
        addMessage("assistant", html);
      }
    } catch (err) {
      removeTyping();
      addMessage("assistant", '<div class="ai-error-bubble">Error de conexión: ' + err.message + "</div>");
    } finally {
      sendBtn.disabled = false;
      inputEl.focus();
    }
  }

  sendBtn.addEventListener("click", function () {
    var q = inputEl.value.trim();
    if (!q) return;
    inputEl.value = "";
    ask(q);
  });

  inputEl.addEventListener("keydown", function (e) {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      sendBtn.click();
    }
  });
  });  // end DOMContentLoaded
})();
