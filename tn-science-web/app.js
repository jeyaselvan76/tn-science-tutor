// CONFIGURATION: Cloudflare Worker API URL
const WORKER_URL = "https://tn-science-tutor-api.jeyaselvan-physics.workers.dev";

let currentMedium = "EM";
let rawChunks = { EM: [], TM: [] };
let miniSearchEngine = null;
let conversationHistory = [];

window.addEventListener("DOMContentLoaded", async () => {
  await loadTextbookData();
});

async function loadTextbookData() {
  const statusEl = document.getElementById("index-status");
  statusEl.textContent = `Loading ${currentMedium} textbook database...`;

  try {
    const filename = currentMedium === "EM" ? "data/science_em_chunks.json" : "data/science_tm_chunks.json";

    // Bypass browser caching to load fresh image mappings
    const res = await fetch(`${filename}?v=${Date.now()}`);
    const data = await res.json();
    rawChunks[currentMedium] = data;

    // Build client-side BM25 search index using MiniSearch
    miniSearchEngine = new MiniSearch({
      fields: ["content", "unit_title", "section_title"],
      storeFields: ["chunk_id", "unit_no", "unit_title", "section_title", "pages", "content", "images"],
      searchOptions: {
        boost: { unit_title: 2, section_title: 3 },
        fuzzy: 0.2,
        prefix: true,
      },
    });

    miniSearchEngine.addAll(
      data.map((c, idx) => ({
        id: idx,
        chunk_id: c.chunk_id,
        unit_no: c.unit_no,
        unit_title: c.unit_title,
        section_title: c.section_title || "",
        pages: c.pages || [],
        content: c.content,
        images: c.images || [],
      }))
    );

    statusEl.textContent = `✓ Ready (${data.length} ${currentMedium} chunks loaded)`;
  } catch (err) {
    statusEl.textContent = `⚠️ Error loading data: ${err.message}`;
    console.error(err);
  }
}

function setMedium(medium) {
  if (currentMedium === medium) return;
  currentMedium = medium;

  const btnEM = document.getElementById("btn-em");
  const btnTM = document.getElementById("btn-tm");
  const welcomeMsg = document.getElementById("welcome-msg");
  const quickPrompts = document.getElementById("quick-prompts");
  const input = document.getElementById("user-input");

  if (medium === "TM") {
    btnTM.className = "px-3 py-1 rounded text-xs font-semibold bg-white text-indigo-700 shadow transition";
    btnEM.className = "px-3 py-1 rounded text-xs font-semibold text-indigo-200 hover:text-white transition";
    welcomeMsg.textContent = "👋 வணக்கம்! 10-ஆம் வகுப்பு அறிவியல் பாடப்புத்தகத்திலிருந்து எந்த கேள்வியையும் கேட்கலாம்.";
    input.placeholder = "அறிவியல் தொடர்பான கேள்வியை உள்ளிடவும்...";
    quickPrompts.innerHTML = `
    <button onclick="sendQuickPrompt('நியூட்டனின் இரண்டாம் இயக்க விதியைக் கூறுக.')" class="bg-indigo-50 text-indigo-700 px-3 py-1 rounded-full border border-indigo-100 hover:bg-indigo-100">நியூட்டன் 2-ஆம் விதி</button>
    <button onclick="sendQuickPrompt('ஸ்நெல் விதியை விளக்குக.')" class="bg-indigo-50 text-indigo-700 px-3 py-1 rounded-full border border-indigo-100 hover:bg-indigo-100">ஸ்நெல் விதி</button>
    <button onclick="sendQuickPrompt('மனிதக் கண் அமைப்பை விளக்குக.')" class="bg-indigo-50 text-indigo-700 px-3 py-1 rounded-full border border-indigo-100 hover:bg-indigo-100">மனித கண்</button>
    `;
  } else {
    btnEM.className = "px-3 py-1 rounded text-xs font-semibold bg-white text-indigo-700 shadow transition";
    btnTM.className = "px-3 py-1 rounded text-xs font-semibold text-indigo-200 hover:text-white transition";
    welcomeMsg.textContent = "👋 Welcome! Ask any physics, chemistry, or biology question from the TN Class 10 textbook.";
    input.placeholder = "Ask a question from Class 10 Science...";
    quickPrompts.innerHTML = `
    <button onclick="sendQuickPrompt('State Newton\\'s Second Law of Motion.')" class="bg-indigo-50 text-indigo-700 px-3 py-1 rounded-full border border-indigo-100 hover:bg-indigo-100">Newton's 2nd Law</button>
    <button onclick="sendQuickPrompt('Explain Snell\\'s law of refraction.')" class="bg-indigo-50 text-indigo-700 px-3 py-1 rounded-full border border-indigo-100 hover:bg-indigo-100">Snell's Law</button>
    <button onclick="sendQuickPrompt('Explain the structure of the human eye.')" class="bg-indigo-50 text-indigo-700 px-3 py-1 rounded-full border border-indigo-100 hover:bg-indigo-100">Human Eye</button>
    `;
  }

  loadTextbookData();
}

function searchRelevantChunks(query, limit = 6) {
  if (!miniSearchEngine) return [];

  const formatChunk = (c) => ({
    chunk_id: c.chunk_id,
    unit_no: c.unit_no,
    unit_title: c.unit_title,
    section_title: c.section_title || "",
    pages: c.pages || [],
    content: c.content || "",
    images: c.images || [],
  });

  const unitMatch = query.match(/(?:unit|chapter|lesson|அலகு|பாடம்)\s*(\d+)/i);
  const targetUnit = unitMatch ? parseInt(unitMatch[1], 10) : null;
  const isBookBack = /(book\s*back|evaluation|exercise|questions|வினாக்கள்|மதிப்பீடு|சரியான விடை|சுருக்கமான விடை|பொருத்துக|கோடிட்ட)/i.test(query);

  if (targetUnit) {
    const allUnitChunks = rawChunks[currentMedium].filter((c) => c.unit_no === targetUnit);

    if (isBookBack) {
      const evalChunks = allUnitChunks.filter(
        (c) =>
        /(evaluation|மதிப்பீடு|choose the correct|பொருத்துக|கோடிட்ட|short answer|numerical)/i.test(c.content || "") ||
        /(evaluation|மதிப்பீடு)/i.test(c.section_title || "")
      );

      if (evalChunks.length > 0) {
        return evalChunks.slice(0, limit).map(formatChunk);
      }
      return allUnitChunks.slice(-limit).map(formatChunk);
    }

    const filteredResults = miniSearchEngine.search(query, {
      filter: (result) => result.unit_no === targetUnit,
    });

    if (filteredResults.length > 0) {
      return filteredResults.slice(0, limit).map(formatChunk);
    }
    return allUnitChunks.slice(0, limit).map(formatChunk);
  }

  const searchResults = miniSearchEngine.search(query);
  return searchResults.slice(0, limit).map(formatChunk);
}

function renderMarkdownWithMath(element, text) {
  const mathExpressions = [];

  // Protect display math
  let protectedText = text.replace(/\$\$([\s\S]*?)\$\$/g, (match) => {
    mathExpressions.push(match);
    return `%%%MATH_BLOCK_${mathExpressions.length - 1}%%%`;
  });

  protectedText = protectedText.replace(/\\\[([\s\S]*?)\\\]/g, (match) => {
    mathExpressions.push(match);
    return `%%%MATH_BLOCK_${mathExpressions.length - 1}%%%`;
  });

  // Protect inline math
  protectedText = protectedText.replace(/(?<!\$)\$(?!\$)(.+?)(?<!\$)\$(?!\$)/g, (match) => {
    mathExpressions.push(match);
    return `%%%MATH_INLINE_${mathExpressions.length - 1}%%%`;
  });

  protectedText = protectedText.replace(/\\\((.+?)\\\)/g, (match) => {
    mathExpressions.push(match);
    return `%%%MATH_INLINE_${mathExpressions.length - 1}%%%`;
  });

  // Parse markdown
  let html = marked.parse(protectedText);

  // Restore math
  html = html.replace(/%%%MATH_(?:BLOCK|INLINE)_(\d+)%%%/g, (_, id) => {
    return mathExpressions[parseInt(id, 10)];
  });

  element.innerHTML = html;

  // Render with KaTeX
  if (window.renderMathInElement) {
    renderMathInElement(element, {
      delimiters: [
        { left: "$$", right: "$$", display: true },
        { left: "\\[", right: "\\]", display: true },
        { left: "$", right: "$", display: false },
        { left: "\\(", right: "\\)", display: false },
      ],
      throwOnError: false,
    });
  }
}

async function sendMessage() {
  const inputEl = document.getElementById("user-input");
  const query = inputEl.value.trim();
  if (!query) return;

  inputEl.value = "";
  appendMessage("user", query);

  // 1. Retrieve matching chunks (including images)
  const matchedChunks = searchRelevantChunks(query, 5);

  // 2. Append assistant container with diagrams & citations
  const assistantBubble = appendMessage("assistant", "...", matchedChunks);
  const contentEl = assistantBubble.querySelector(".message-content");

  try {
    const response = await fetch(WORKER_URL, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        query: query,
        contextChunks: matchedChunks,
        medium: currentMedium,
        history: conversationHistory.slice(-4),
      }),
    });

    if (!response.ok) {
      throw new Error(`Worker returned status ${response.status}`);
    }

    // 3. Handle SSE stream
    const reader = response.body.getReader();
    const decoder = new TextDecoder();
    let fullResponse = "";
    contentEl.innerHTML = "";

    while (true) {
      const { done, value } = await reader.read();
      if (done) break;

      const chunk = decoder.decode(value);
      const lines = chunk.split("\n");

      for (const line of lines) {
        if (line.startsWith("data: ")) {
          const jsonStr = line.replace("data: ", "").trim();
          if (!jsonStr || jsonStr === "[DONE]") continue;

          try {
            const parsed = JSON.parse(jsonStr);
            const textToken = parsed.candidates?.[0]?.content?.parts?.[0]?.text || "";
            fullResponse += textToken;

            renderMarkdownWithMath(contentEl, fullResponse);
          } catch (e) {
            // Ignore incomplete SSE JSON chunks
          }
        }
      }
    }

    conversationHistory.push({ role: "user", text: query });
    conversationHistory.push({ role: "model", text: fullResponse });
  } catch (err) {
    contentEl.innerHTML = `<span class="text-red-500">Error: Unable to get response (${err.message}). Ensure Cloudflare Worker URL is configured.</span>`;
  }
}

function appendMessage(role, text, sources = []) {
  const container = document.getElementById("chat-container");
  const wrapper = document.createElement("div");
  wrapper.className = role === "user" ? "flex justify-end" : "flex justify-start";

  const bubble = document.createElement("div");
  bubble.className =
  role === "user"
  ? "bg-indigo-600 text-white rounded-2xl rounded-tr-none px-4 py-3 max-w-[85%] text-sm shadow-sm"
  : "bg-white border border-slate-200 text-slate-800 rounded-2xl rounded-tl-none px-5 py-4 max-w-[90%] text-sm shadow-sm space-y-2";

  let sourcesHtml = "";
  if (role === "assistant" && sources && sources.length > 0) {
    // 1. Identify primary Unit No from top matching chunk to filter out cross-unit noise
    const primaryUnitNo = sources[0].unit_no;

    // 2. Collect images strictly from chunks belonging to the primary unit
    const filteredImages = [];
    sources
    .filter((s) => s.unit_no === primaryUnitNo || primaryUnitNo === 0)
    .slice(0, 3)
    .forEach((s) => {
      if (s.images && Array.isArray(s.images) && s.images.length > 0) {
        filteredImages.push(...s.images);
      }
    });

    // 3. Deduplicate and limit to top 2 most relevant diagrams
    const uniqueImages = [...new Set(filteredImages)].slice(0, 2);

    let imagesHtml = "";
    if (uniqueImages.length > 0) {
      imagesHtml = `
      <div class="mt-3 pt-2.5 border-t border-slate-100">
      <div class="font-semibold text-slate-700 text-xs mb-2 flex items-center gap-1.5">
      <span>🖼️</span> <span>Textbook Figures & Diagrams:</span>
      </div>
      <div class="flex flex-wrap gap-2.5">
      ${uniqueImages
        .map(
          (imgSrc) => `
          <a href="${imgSrc}" target="_blank" rel="noopener noreferrer" class="group block border border-slate-200 rounded-lg p-1.5 bg-slate-50 hover:border-indigo-400 shadow-sm transition">
          <img src="${imgSrc}" class="max-h-40 max-w-[220px] object-contain rounded bg-white" alt="Textbook Figure" onerror="this.parentElement.style.display='none'" />
          <span class="block text-[10px] text-center text-slate-500 group-hover:text-indigo-600 font-medium mt-1">🔍 Click to enlarge</span>
          </a>`
        )
        .join("")}
        </div>
        </div>`;
    }

    // 4. Build unique citations tags
    sourcesHtml = `
    <div class="mt-3 pt-2 border-t border-slate-100 text-[11px] text-slate-500">
    <span class="font-semibold text-slate-600">📖 Textbook Citations:</span>
    <div class="flex flex-wrap gap-1.5 mt-1">
    ${sources
      .map(
        (s) =>
        `<span class="bg-slate-100 border border-slate-200 px-2 py-0.5 rounded text-slate-600">Unit ${s.unit_no} (P.${(s.pages || []).join(",")})</span>`
      )
      .join("")}
      </div>
      ${imagesHtml}
      </div>`;
  }

  const contentDiv = document.createElement("div");
  contentDiv.className = "message-content";

  if (role === "user") {
    contentDiv.textContent = text;
  } else if (text !== "...") {
    renderMarkdownWithMath(contentDiv, text);
  } else {
    contentDiv.textContent = "...";
  }

  bubble.appendChild(contentDiv);
  if (sourcesHtml) {
    bubble.insertAdjacentHTML("beforeend", sourcesHtml);
  }

  wrapper.appendChild(bubble);
  container.appendChild(wrapper);
  container.scrollTop = container.scrollHeight;
  return bubble;
}

function sendQuickPrompt(prompt) {
  document.getElementById("user-input").value = prompt;
  sendMessage();
}

function handleKeyDown(e) {
  if (e.key === "Enter" && !e.shiftKey) {
    e.preventDefault();
    sendMessage();
  }
}
