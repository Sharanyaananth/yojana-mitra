// ============ Scheme directory ============
const grid = document.getElementById("grid");
const search = document.getElementById("search");
const chipsBox = document.getElementById("chips");
const countEl = document.getElementById("count");
let SCHEMES = [];
let activeCat = "All";

const esc = (s) => String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

async function loadSchemes() {
  const res = await fetch("/api/schemes");
  SCHEMES = await res.json();
  const cats = ["All", ...new Set(SCHEMES.map((s) => s.category))];
  chipsBox.innerHTML = cats.map((c) => `<button class="chip ${c === "All" ? "active" : ""}" data-cat="${esc(c)}">${esc(c)}</button>`).join("");
  chipsBox.onclick = (e) => {
    if (!e.target.dataset.cat) return;
    activeCat = e.target.dataset.cat;
    chipsBox.querySelectorAll(".chip").forEach((b) => b.classList.toggle("active", b.dataset.cat === activeCat));
    render();
  };
  render();
}

function render() {
  const q = search.value.trim().toLowerCase();
  const list = SCHEMES.filter((s) =>
    (activeCat === "All" || s.category === activeCat) &&
    (!q || JSON.stringify(s).toLowerCase().includes(q))
  );
  countEl.textContent = `${list.length} scheme${list.length === 1 ? "" : "s"} found`;
  grid.innerHTML = list.map((s) => `
    <article class="card">
      <span class="tag">${esc(s.category)}</span>
      <h3>${esc(s.name)}</h3>
      <p><b>For:</b> ${esc(s.for_whom)}</p>
      <p>${esc(s.benefits)}</p>
      <details><summary>Eligibility & documents</summary>
        <p style="margin-top:6px">${esc(s.eligibility)}</p>
        <ul>${s.documents.map((d) => `<li>${esc(d)}</li>`).join("")}</ul>
        <p style="margin-top:6px"><b>Apply:</b> ${esc(s.how_to_apply)}</p>
      </details>
      <div class="actions">
        <a href="${esc(s.link)}" target="_blank" rel="noopener">Official site ↗</a>
        <button class="linkbtn" data-ask="${esc(s.name)}">Ask bot</button>
      </div>
    </article>`).join("");
}
search.addEventListener("input", render);
grid.addEventListener("click", (e) => {
  const name = e.target.dataset.ask;
  if (name) { openChat(); send(`Am I eligible for ${name}? What documents do I need?`); }
});

// ============ Chat widget ============
const chat = document.getElementById("chat");
const messages = document.getElementById("messages");
const form = document.getElementById("chatForm");
const input = document.getElementById("msg");
const langSel = document.getElementById("lang");
const suggestBox = document.getElementById("suggest");
const history = []; // [{role, content}] sent back to the API for memory

const GREETING = {
  en: "Namaste! 🙏 Tell me about yourself (age, work, village/city, state) and I'll find government schemes for you.",
  hi: "नमस्ते! 🙏 अपने बारे में बताइए (उम्र, काम, गाँव/शहर, राज्य) — मैं आपके लिए सरकारी योजनाएँ ढूँढूँगा।",
  mr: "नमस्कार! 🙏 तुमच्याबद्दल सांगा (वय, काम, गाव/शहर, राज्य) — मी तुमच्यासाठी सरकारी योजना शोधतो.",
  ta: "வணக்கம்! 🙏 உங்களைப் பற்றி சொல்லுங்கள் (வயது, வேலை, கிராமம்/நகரம், மாநிலம்) — உங்களுக்கான அரசுத் திட்டங்களைக் கண்டுபிடிக்கிறேன்.",
  te: "నమస్కారం! 🙏 మీ గురించి చెప్పండి (వయస్సు, పని, గ్రామం/నగరం, రాష్ట్రం) — మీకు సరిపోయే ప్రభుత్వ పథకాలు చూపిస్తాను.",
  kn: "ನಮಸ್ಕಾರ! 🙏 ನಿಮ್ಮ ಬಗ್ಗೆ ಹೇಳಿ (ವಯಸ್ಸು, ಕೆಲಸ, ಊರು/ನಗರ, ರಾಜ್ಯ) — ನಿಮಗೆ ಸರ್ಕಾರಿ ಯೋಜನೆಗಳನ್ನು ಹುಡುಕುತ್ತೇನೆ.",
  bn: "নমস্কার! 🙏 আপনার সম্পর্কে বলুন (বয়স, কাজ, গ্রাম/শহর, রাজ্য) — আমি আপনার জন্য সরকারি প্রকল্প খুঁজে দেব।",
  gu: "નમસ્તે! 🙏 તમારા વિશે જણાવો (ઉંમર, કામ, ગામ/શહેર, રાજ્ય) — હું તમારા માટે સરકારી યોજનાઓ શોધીશ.",
};
const SUGGEST = {
  en: ["I am a small farmer with 1 acre land", "Schemes for women", "I want a loan to start a shop", "Pension schemes for me"],
  hi: ["मैं 1 एकड़ ज़मीन वाला किसान हूँ", "महिलाओं के लिए योजनाएँ", "दुकान खोलने के लिए लोन चाहिए"],
  mr: ["मी अल्पभूधारक शेतकरी आहे", "महिलांसाठी योजना", "पेन्शन योजना"],
  ta: ["நான் ஒரு சிறு விவசாயி", "பெண்களுக்கான திட்டங்கள்", "கடை தொடங்க கடன் வேண்டும்"],
};

function openChat() {
  chat.classList.remove("hidden");
  if (!messages.children.length) greet();
  input.focus();
}
function greet() {
  const l = langSel.value;
  addMsg("bot", GREETING[l] || GREETING.en);
  suggestBox.innerHTML = (SUGGEST[l] || SUGGEST.en).map((s) => `<button type="button">${esc(s)}</button>`).join("");
}
["chatFab", "openChatHero", "openChatNav"].forEach((id) =>
  document.getElementById(id).addEventListener("click", (e) => { e.preventDefault(); chat.classList.contains("hidden") ? openChat() : chat.classList.add("hidden"); })
);
document.getElementById("chatClose").onclick = () => chat.classList.add("hidden");
langSel.onchange = greet;
suggestBox.onclick = (e) => { if (e.target.tagName === "BUTTON") send(e.target.textContent); };

// Tiny, safe markdown: **bold**, bullet lists, links
function md(text) {
  let h = esc(text)
    .replace(/\*\*(.+?)\*\*/g, "<b>$1</b>")
    .replace(/(https?:\/\/[^\s)<]+)/g, '<a href="$1" target="_blank" rel="noopener">$1</a>');
  const lines = h.split("\n");
  let out = "", inList = false;
  for (const line of lines) {
    const m = line.match(/^\s*(?:[-*•]|\d+\.)\s+(.*)/);
    if (m) { if (!inList) { out += "<ul>"; inList = true; } out += `<li>${m[1]}</li>`; }
    else { if (inList) { out += "</ul>"; inList = false; } out += line.trim() ? `${line.replace(/^#+\s*/, "")}<br>` : "<br>"; }
  }
  return out + (inList ? "</ul>" : "");
}

function addMsg(role, text, sources) {
  const div = document.createElement("div");
  div.className = `msg ${role}`;
  div.innerHTML = role === "bot" ? md(text) : esc(text);
  if (sources && sources.length) {
    div.innerHTML += `<div class="src">📚 Sources: ${sources.map((s) => `<a href="${esc(s.link)}" target="_blank">${esc(s.name.split("(")[0].trim())}</a>`).join(" · ")}</div>`;
  }
  messages.appendChild(div);
  messages.scrollTop = messages.scrollHeight;
  return div;
}

function getProfile() {
  const p = {};
  ["age", "gender", "occupation", "area", "state", "category", "income"].forEach((k) => {
    const v = document.getElementById("p_" + k).value.trim();
    if (v) p[k] = v;
  });
  return Object.keys(p).length ? p : null;
}

async function send(text) {
  text = text.trim();
  if (!text) return;
  suggestBox.innerHTML = "";
  addMsg("user", text);
  input.value = "";
  const typing = addMsg("bot", "Searching schemes…");
  typing.classList.add("typing");
  try {
    const res = await fetch("/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ message: text, language: langSel.value, profile: getProfile(), history }),
    });
    const data = await res.json();
    typing.remove();
    addMsg("bot", data.answer, data.sources);
    history.push({ role: "user", content: text }, { role: "assistant", content: data.answer });
  } catch (err) {
    typing.remove();
    addMsg("bot", "⚠️ Could not reach the server. Is `uvicorn app.main:app` running?");
  }
}
form.addEventListener("submit", (e) => { e.preventDefault(); send(input.value); });

loadSchemes();
