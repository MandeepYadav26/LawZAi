/* LowZAI — Lumeo HTML/CSS Edition Main Application Logic */

(function () {
  const api = window.LowZAIApi;
  const LOCAL_HISTORY_KEY = "lowzai_lumeo_local_history";

  const state = {
    user: api.getUser(),
    view: "home",
    module: "",
    moduleLabel: "LowZAI Legal RAG",
    jurisdiction: "India",
    style: "Simple English",
    showCitations: true,
    messages: [],
    history: loadLocalHistory(),
    loading: false,
    attachedText: "",
    attachedName: "",
    trafficSlug: "",
    indianSlug: "",
    authMode: "login",
  };

  const OFFICIAL_PORTALS = [
    { name: "India Code", purpose: "Central & State Acts", url: "https://www.indiacode.nic.in/" },
    { name: "Ministry of Road Transport & Highways", purpose: "Traffic regulations & CMVR", url: "https://morth.nic.in/" },
    { name: "e-Gazette of India", purpose: "Official government notifications", url: "https://egazette.gov.in/" },
    { name: "Supreme Court of India", purpose: "Landmark judgments", url: "https://www.sci.gov.in/" },
    { name: "eCourts Services", purpose: "Court records & procedure", url: "https://ecourts.gov.in/" },
    { name: "National Cyber Crime Reporting Portal", purpose: "Cybercrime complaints (1930)", url: "https://cybercrime.gov.in/" },
    { name: "National Consumer Helpline", purpose: "Consumer grievance redressal", url: "https://consumerhelpline.gov.in/" },
  ];

  // Utility: Safe HTML escaping
  function esc(str) {
    return String(str ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function formatInlineBold(text) {
    return esc(text)
      .replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>")
      .replace(/\*([^*\n]+)\*/g, "<em>$1</em>");
  }

  function parseTableCells(line) {
    return line
      .trim()
      .replace(/^\|/, "")
      .replace(/\|$/, "")
      .split("|")
      .map((c) => c.trim());
  }

  function isTableSeparator(line) {
    const cells = parseTableCells(line);
    return cells.length >= 2 && cells.every((c) => /^:?-{2,}:?$/.test(c));
  }

  function renderProseHtml(text) {
    if (!text) return "";
    const blocks = String(text)
      .split(/\n{2,}/)
      .map((b) => b.trim())
      .filter(Boolean);

    return blocks
      .map((block) => {
        const lines = block
          .split("\n")
          .map((l) => l.trim())
          .filter(Boolean);
        if (lines.length >= 3 && lines[0].includes("|") && isTableSeparator(lines[1])) {
          const headers = parseTableCells(lines[0])
            .map((h) => `<th>${formatInlineBold(h)}</th>`)
            .join("");
          const rows = lines
            .slice(2)
            .filter((l) => l.includes("|"))
            .map((l) => {
              const cells = parseTableCells(l)
                .map((c) => `<td>${formatInlineBold(c)}</td>`)
                .join("");
              return `<tr>${cells}</tr>`;
            })
            .join("");
          return `<div class="legal-table-wrap"><table class="legal-table"><thead><tr>${headers}</tr></thead><tbody>${rows}</tbody></table></div>`;
        }
        const isList = lines.length > 0 && lines.every((l) => /^([-*]|\d+\.)\s+/.test(l));
        if (isList) {
          const items = lines
            .map((l) => `<li>${formatInlineBold(l.replace(/^([-*]|\d+\.)\s+/, ""))}</li>`)
            .join("");
          return `<ul>${items}</ul>`;
        }
        return `<p>${lines.map(formatInlineBold).join("<br/>")}</p>`;
      })
      .join("");
  }

  function loadLocalHistory() {
    try {
      const raw = localStorage.getItem(LOCAL_HISTORY_KEY);
      return raw ? JSON.parse(raw) : [];
    } catch {
      return [];
    }
  }

  function saveLocalHistory(items) {
    try {
      localStorage.setItem(LOCAL_HISTORY_KEY, JSON.stringify(items.slice(0, 25)));
    } catch {
      // Ignore storage quota issues
    }
  }

  function showToast(msg) {
    const stack = document.getElementById("toastStack");
    const el = document.createElement("div");
    el.className = "toast";
    el.textContent = msg;
    stack.appendChild(el);
    setTimeout(() => {
      el.style.opacity = "0";
      el.style.transform = "translateY(8px)";
      el.style.transition = "all 0.2s ease";
      setTimeout(() => el.remove(), 220);
    }, 2400);
  }

  // Greeting & User Avatar
  function updateGreetingAndAvatar() {
    const hour = new Date().getHours();
    const part = hour < 12 ? "Good Morning" : hour < 17 ? "Good Afternoon" : "Good Evening";
    const firstName = state.user ? state.user.full_name.split(" ")[0] : "Citizen";
    document.getElementById("greetingLine").textContent = `${part}, ${firstName}`;
    document.getElementById("avatarInitials").textContent = state.user
      ? state.user.full_name.slice(0, 1).toUpperCase()
      : "C";
  }

  // View Switching
  function switchView(viewName) {
    state.view = viewName;
    const isChat = viewName === "home" || viewName === "chat";

    document.querySelectorAll(".view-section").forEach((sec) => {
      sec.classList.remove("is-active");
      sec.hidden = true;
    });
    const targetId = isChat ? "view-chat" : `view-${viewName}`;
    const targetEl = document.getElementById(targetId);
    if (targetEl) {
      targetEl.hidden = false;
      requestAnimationFrame(() => targetEl.classList.add("is-active"));
    }

    document.querySelectorAll(".rail-btn[data-view]").forEach((btn) => {
      btn.classList.toggle("is-active", btn.dataset.view === viewName);
    });

    closeMobileRail();

    if (viewName === "traffic") loadTrafficExplorer();
    if (viewName === "laws") loadIndianExplorer();
    if (viewName === "about") renderOfficialSources();
    if (viewName === "dataset") loadDatasetInventory();
  }

  function closeAllPopovers() {
    document.querySelectorAll(".popover-menu.is-open").forEach((p) => p.classList.remove("is-open"));
    document.querySelectorAll("[aria-expanded='true']").forEach((b) => b.setAttribute("aria-expanded", "false"));
  }

  function togglePopover(btnId, menuId) {
    const btn = document.getElementById(btnId);
    const menu = document.getElementById(menuId);
    const wasOpen = menu.classList.contains("is-open");
    closeAllPopovers();
    if (!wasOpen) {
      menu.classList.add("is-open");
      btn.setAttribute("aria-expanded", "true");
    }
  }

  // Drawers & Modals
  function openBackdrop() {
    document.getElementById("backdrop").hidden = false;
  }
  function closeOverlays() {
    document.getElementById("backdrop").hidden = true;
    document.getElementById("historyDrawer").classList.remove("is-open");
    document.getElementById("historyDrawer").setAttribute("aria-hidden", "true");
    ["searchModal", "authModal", "infoModal"].forEach((id) => {
      document.getElementById(id).hidden = true;
    });
    closeMobileRail();
  }
  function closeMobileRail() {
    document.querySelector(".icon-rail").classList.remove("is-mobile-open");
  }

  function openHistoryDrawer() {
    closeAllPopovers();
    openBackdrop();
    const drawer = document.getElementById("historyDrawer");
    drawer.classList.add("is-open");
    drawer.setAttribute("aria-hidden", "false");
    renderHistoryDrawer();
    if (state.user) {
      api
        .getHistory(25)
        .then((rows) => {
          state.history = rows;
          renderHistoryDrawer();
        })
        .catch(() => {});
    }
  }

  function renderHistoryDrawer() {
    const container = document.getElementById("historyList");
    if (!state.history.length) {
      container.innerHTML = `<div class="law-desc" style="padding:12px;">No saved queries yet. Ask a legal question to start your history.</div>`;
      return;
    }
    container.innerHTML = state.history
      .map(
        (item, idx) => `
      <button type="button" class="history-item" data-history-idx="${idx}">
        <p>${esc(item.query_text)}</p>
        <span>${esc(item.detected_category || "Legal Inquiry")}</span>
      </button>`
      )
      .join("");

    container.querySelectorAll("[data-history-idx]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const item = state.history[Number(btn.dataset.historyIdx)];
        if (item?.response) {
          state.messages = [{ question: item.query_text, result: item.response }];
          renderThread();
          switchView("chat");
          closeOverlays();
        }
      });
    });
  }

  // Thread Rendering
  function buildInfoCard(title, items) {
    if (!items || !items.length) return "";
    return `
      <div class="citation-card">
        <h4>${esc(title)}</h4>
        <ul>${items.map((x) => `<li>${esc(x)}</li>`).join("")}</ul>
      </div>`;
  }

  function renderThread() {
    const stage = document.getElementById("chatStage");
    const hero = document.getElementById("welcomeHero");
    const examples = document.getElementById("examplesBlock");
    const thread = document.getElementById("threadContainer");

    const hasActivity = state.messages.length > 0 || state.loading;
    stage.classList.toggle("has-messages", hasActivity);
    hero.hidden = hasActivity;
    examples.hidden = hasActivity;
    thread.hidden = !hasActivity;

    if (!hasActivity) {
      thread.innerHTML = "";
      return;
    }

    let html = state.messages
      .map((entry, idx) => {
        const r = entry.result;
        const isSuggestions = r.engine_mode === "topic_suggestions";
        const badgeCls = r.grounded || isSuggestions ? "badge-verified" : "badge-fallback";
        const badgeText = r.grounded
          ? "Verified Source Grounded"
          : isSuggestions
            ? "Suggested Questions"
            : "Outside Indexed Coverage";

        const cardsHtml = r.grounded
          ? `<div class="citation-grid">
              ${buildInfoCard("Applicable Law", r.applicable_law)}
              ${buildInfoCard("Relevant Provisions", r.relevant_provisions)}
              ${buildInfoCard("Applicable Penalties", r.applicable_penalties)}
              ${buildInfoCard("Supreme Court Judgments", r.supreme_court_judgments)}
              ${buildInfoCard("Exceptions", r.exceptions)}
              ${buildInfoCard("State-Specific Notes", r.state_specific_rules)}
            </div>`
          : "";

        const sourcesHtml = r.official_sources?.length
          ? `<div class="sources-row">
              <span class="row-label">Official Sources:</span>
              ${r.official_sources
                .map(
                  (s) =>
                    `<a class="source-pill" href="${esc(s.url)}" target="_blank" rel="noreferrer">${esc(s.source)} ↗</a>`
                )
                .join("")}
            </div>`
          : "";

        const followUpsHtml = r.follow_up_suggestions?.length
          ? `<div class="followup-row">
              <span class="row-label">${isSuggestions ? "Try asking:" : "Follow-up:"}</span>
              ${r.follow_up_suggestions
                .map(
                  (q) =>
                    `<button type="button" class="followup-pill" data-followup="${esc(q)}">${esc(q)} →</button>`
                )
                .join("")}
            </div>`
          : "";

        const citationBlock = state.showCitations
          ? `<div class="citation-section">${cardsHtml}${sourcesHtml}</div>`
          : "";

        return `
          <div class="msg-user-row">
            <div class="msg-user-bubble">${esc(entry.question)}</div>
          </div>
          <div class="msg-ai-row">
            <div class="mini-orb" aria-hidden="true"></div>
            <div class="msg-ai-body">
              <div class="ai-meta-row">
                <div class="ai-badges">
                  <span class="badge ${badgeCls}">${badgeText}</span>
                  <span class="badge badge-neutral">${esc(r.category)}</span>
                  <span class="badge badge-neutral">${esc(r.jurisdiction)}</span>
                </div>
                <button type="button" class="copy-btn" data-copy-idx="${idx}">Copy</button>
              </div>
              <div class="ai-prose">${renderProseHtml(r.answer_summary)}</div>
              ${citationBlock}
              ${followUpsHtml}
              <p class="disclaimer-note">${esc(r.disclaimer || "")}${r.last_verified ? ` • Last verified: ${esc(r.last_verified)}` : ""}</p>
            </div>
          </div>`;
      })
      .join("");

    if (state.loading && state.pendingQuestion) {
      html += `
        <div class="msg-user-row">
          <div class="msg-user-bubble">${esc(state.pendingQuestion)}</div>
        </div>
        <div class="msg-ai-row">
          <div class="mini-orb" aria-hidden="true"></div>
          <div class="msg-ai-body">
            <div class="typing-indicator">
              <span class="dot"></span>
              <span class="dot"></span>
              <span class="dot"></span>
              <span>Searching verified Indian statutes &amp; judgments...</span>
            </div>
          </div>
        </div>`;
    }

    thread.innerHTML = html;

    thread.querySelectorAll("[data-copy-idx]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const msg = state.messages[Number(btn.dataset.copyIdx)];
        if (!msg) return;
        navigator.clipboard?.writeText(msg.result.answer_summary);
        btn.textContent = "Copied ✓";
        setTimeout(() => (btn.textContent = "Copy"), 1600);
      });
    });

    thread.querySelectorAll("[data-followup]").forEach((btn) => {
      btn.addEventListener("click", () => {
        submitQuestion(btn.dataset.followup);
      });
    });

    const canvas = document.querySelector(".main-canvas");
    canvas.scrollTo({ top: canvas.scrollHeight, behavior: "smooth" });
  }

  async function submitQuestion(rawText) {
    const questionText = rawText.trim();
    if (!questionText || state.loading) return;

    const finalQuery = state.attachedText
      ? `${questionText}\n[Attached context from ${state.attachedName}]: ${state.attachedText.slice(0, 450)}`
      : questionText;

    state.loading = true;
    state.pendingQuestion = questionText;
    const input = document.getElementById("promptInput");
    input.value = "";
    input.style.height = "";
    document.getElementById("sendBtn").disabled = true;

    if (state.view !== "home" && state.view !== "chat") {
      switchView("chat");
    }
    renderThread();

    try {
      const historyContext = state.messages.slice(-3).map((m) => ({
        query: m.question,
        summary: (m.result?.answer_summary || "").slice(0, 350),
      }));

      const result = await api.askQuestion({
        query: finalQuery,
        jurisdiction: state.jurisdiction === "India" ? null : state.jurisdiction,
        module: state.module || null,
        session_id: "lumeo-web-session",
        conversation_history: historyContext,
      });

      state.messages.push({ question: questionText, result });
      clearAttachment();

      if (state.user) {
        api.getHistory(25).then((rows) => (state.history = rows)).catch(() => {});
      } else {
        state.history = [
          {
            id: `local-${Date.now()}`,
            query_text: questionText,
            detected_category: result.category,
            response: result,
          },
          ...state.history,
        ].slice(0, 25);
        saveLocalHistory(state.history);
      }
    } catch (err) {
      showToast(err.message || "Could not reach LowZAI backend on port 8000.");
    } finally {
      state.loading = false;
      state.pendingQuestion = "";
      document.getElementById("sendBtn").disabled = false;
      renderThread();
    }
  }

  function clearAttachment() {
    state.attachedText = "";
    state.attachedName = "";
    const row = document.getElementById("attachedChipRow");
    row.hidden = true;
    row.innerHTML = "";
  }

  function startNewThread() {
    state.messages = [];
    clearAttachment();
    renderThread();
    switchView("home");
    document.getElementById("promptInput").focus();
  }

  // Explorers
  async function loadTrafficExplorer() {
    const chipsEl = document.getElementById("trafficCategoryChips");
    const gridEl = document.getElementById("trafficRecordsGrid");
    try {
      const cats = await api.getTrafficCategories();
      chipsEl.innerHTML =
        `<button class="filter-chip ${state.trafficSlug === "" ? "is-active" : ""}" data-tslug="">All 14 Categories</button>` +
        cats
          .map(
            (c) =>
              `<button class="filter-chip ${state.trafficSlug === c.slug ? "is-active" : ""}" data-tslug="${esc(c.slug)}">${esc(c.name)} (${c.record_count})</button>`
          )
          .join("");

      chipsEl.querySelectorAll("[data-tslug]").forEach((btn) => {
        btn.addEventListener("click", () => {
          state.trafficSlug = btn.dataset.tslug;
          loadTrafficExplorer();
        });
      });

      const records = await api.getTrafficLaws({
        category_slug: state.trafficSlug || undefined,
        vehicle_type: document.getElementById("trafficVehicleSelect").value,
        q: document.getElementById("trafficSearchInput").value.trim() || undefined,
      });

      gridEl.innerHTML = records.length
        ? records.map(renderLawCard).join("")
        : `<p class="law-desc">No matching traffic law provisions found.</p>`;
      bindAskLinks(gridEl);
    } catch (err) {
      gridEl.innerHTML = `<p class="form-error">${esc(err.message)}</p>`;
    }
  }

  async function loadIndianExplorer() {
    const catGrid = document.getElementById("indianCategoriesGrid");
    const recGrid = document.getElementById("indianRecordsGrid");
    const countEl = document.getElementById("lawsCount");
    try {
      const cats = await api.getIndianCategories();
      catGrid.innerHTML = cats
        .map(
          (c) => `
        <button type="button" class="cat-card ${state.indianSlug === c.slug ? "is-active" : ""}" data-islug="${esc(c.slug)}">
          <div class="cat-card-top">
            <span>${esc(c.name)}</span>
            <span class="badge badge-neutral">${c.record_count}</span>
          </div>
          <p>${esc(c.description)}</p>
        </button>`
        )
        .join("");

      catGrid.querySelectorAll("[data-islug]").forEach((btn) => {
        btn.addEventListener("click", () => {
          state.indianSlug = state.indianSlug === btn.dataset.islug ? "" : btn.dataset.islug;
          loadIndianExplorer();
        });
      });

      const records = await api.searchLaws({
        module: "indian_law",
        category_slug: state.indianSlug || undefined,
        q: document.getElementById("lawsSearchInput").value.trim() || undefined,
      });
      countEl.textContent = records.length;
      recGrid.innerHTML = records.length
        ? records.map(renderLawCard).join("")
        : `<p class="law-desc">No provisions match this filter.</p>`;
      bindAskLinks(recGrid);
    } catch (err) {
      recGrid.innerHTML = `<p class="form-error">${esc(err.message)}</p>`;
    }
  }

  function renderLawCard(rec) {
    const penalty = rec.penalties?.first_offense
      ? `<div class="law-penalty"><strong>Penalty / Effect:</strong> ${esc(rec.penalties.first_offense)}</div>`
      : "";
    return `
      <article class="law-card">
        <div>
          <span class="badge badge-verified">${esc(rec.category)}</span>
          <h3>${esc(rec.topic)}</h3>
          <p class="law-sub">${esc(rec.act)} — ${esc(rec.section)}</p>
          <p class="law-desc">${esc(rec.summary)}</p>
          ${penalty}
        </div>
        <div class="law-card-footer">
          <span>${esc(rec.jurisdiction)} • Verified ${esc(rec.last_verified)}</span>
          <button type="button" class="ask-link-btn" data-ask-prompt="Explain ${esc(rec.topic)} (${esc(rec.section)})">Ask LowZAI →</button>
        </div>
      </article>`;
  }

  function bindAskLinks(container) {
    container.querySelectorAll("[data-ask-prompt]").forEach((btn) => {
      btn.addEventListener("click", () => {
        submitQuestion(btn.dataset.askPrompt);
      });
    });
  }

  function renderOfficialSources() {
    const grid = document.getElementById("officialSourcesGrid");
    grid.innerHTML = OFFICIAL_PORTALS.map(
      (p) => `
      <a class="law-card" href="${esc(p.url)}" target="_blank" rel="noreferrer">
        <div>
          <span class="badge badge-neutral">Official Government Portal</span>
          <h3>${esc(p.name)} ↗</h3>
          <p class="law-desc">${esc(p.purpose)}</p>
        </div>
      </a>`
    ).join("");
  }

  async function loadDatasetInventory() {
    const noteEl = document.getElementById("datasetNote");
    const statsEl = document.getElementById("datasetStatsRow");
    const listEl = document.getElementById("datasetInventoryList");
    try {
      const [inv, health] = await Promise.all([api.getInventory(), api.health()]);
      noteEl.textContent = inv.coverage_note || "Live dataset inventory";
      statsEl.innerHTML = `
        <div class="stat-card"><strong>${health.indexed_documents}</strong><span>Indexed Legal Records</span></div>
        <div class="stat-card"><strong>${health.indexed_chunks}</strong><span>Vector Chunks</span></div>
        <div class="stat-card"><strong>${esc(health.vector_backend)}</strong><span>Search Backend</span></div>`;

      const indianList = inv.modules?.indian_law || [];
      listEl.innerHTML = indianList
        .map(
          (item) => `
        <div class="inv-item">
          <span>${esc(item.category)}</span>
          <span class="badge badge-verified">${esc(item.status)}</span>
        </div>`
        )
        .join("");
    } catch (err) {
      noteEl.textContent = `Unable to load inventory: ${err.message}`;
    }
  }

  // Search Modal
  function openSearchModal() {
    closeAllPopovers();
    openBackdrop();
    const modal = document.getElementById("searchModal");
    modal.hidden = false;
    const input = document.getElementById("globalSearchInput");
    input.value = "";
    input.focus();
    runGlobalSearch("");
  }

  async function runGlobalSearch(term) {
    const container = document.getElementById("globalSearchResults");
    const q = term.trim().toLowerCase();
    const histMatches = state.history.filter(
      (h) => !q || h.query_text.toLowerCase().includes(q)
    );

    let html = histMatches
      .slice(0, 4)
      .map(
        (h) => `
      <button type="button" class="history-item" data-search-ask="${esc(h.query_text)}">
        <p>${esc(h.query_text)}</p>
        <span>Recent thread • ${esc(h.detected_category || "Legal")}</span>
      </button>`
      )
      .join("");

    if (q.length >= 2) {
      try {
        const lawHits = await api.searchLaws({ q });
        html += lawHits
          .slice(0, 6)
          .map(
            (rec) => `
          <button type="button" class="history-item" data-search-ask="Explain ${esc(rec.topic)} (${esc(rec.section)})">
            <p>${esc(rec.topic)}</p>
            <span>${esc(rec.act)} — ${esc(rec.section)}</span>
          </button>`
          )
          .join("");
      } catch {
        // Ignore live law search errors
      }
    }

    container.innerHTML = html || `<p class="law-desc">No matches found.</p>`;
    container.querySelectorAll("[data-search-ask]").forEach((btn) => {
      btn.addEventListener("click", () => {
        closeOverlays();
        submitQuestion(btn.dataset.searchAsk);
      });
    });
  }

  // Auth Modal
  function openAuthModal() {
    closeAllPopovers();
    openBackdrop();
    document.getElementById("authModal").hidden = false;
    renderAuthModalBody();
  }

  function renderAuthModalBody() {
    const title = document.getElementById("authModalTitle");
    const body = document.getElementById("authModalBody");

    if (state.user) {
      title.textContent = "Your Profile";
      body.innerHTML = `
        <div class="modal-form">
          <div class="field-label">Name <div class="law-penalty">${esc(state.user.full_name)}</div></div>
          <div class="field-label">Email <div class="law-penalty">${esc(state.user.email)}</div></div>
          <div class="field-label">Preferred Language <div class="law-penalty">${esc(state.user.preferred_language)}</div></div>
          <button type="button" class="pill-btn-dark" id="logoutBtn" style="justify-content:center;">Logout</button>
        </div>`;
      document.getElementById("logoutBtn").addEventListener("click", () => {
        api.clearSession();
        state.user = null;
        state.history = loadLocalHistory();
        updateGreetingAndAvatar();
        closeOverlays();
        showToast("Logged out");
      });
      return;
    }

    const isSignup = state.authMode === "signup";
    title.textContent = isSignup ? "Create LowZAI Account" : "Sign in to LowZAI";
    body.innerHTML = `
      <form class="modal-form" id="authForm">
        ${
          isSignup
            ? `<label class="field-label">Full Name<input class="text-input" type="text" id="authName" required minlength="2" /></label>`
            : ""
        }
        <label class="field-label">Email<input class="text-input" type="email" id="authEmail" required /></label>
        <label class="field-label">Password<input class="text-input" type="password" id="authPassword" required minlength="6" /></label>
        <div class="form-error" id="authError" hidden></div>
        <button type="submit" class="pill-btn-dark" style="justify-content:center;">${isSignup ? "Create Account" : "Sign In"}</button>
        <button type="button" class="form-switch-btn" id="authSwitchBtn">
          ${isSignup ? "Already have an account? Sign in" : "New to LowZAI? Create an account"}
        </button>
      </form>`;

    document.getElementById("authSwitchBtn").addEventListener("click", () => {
      state.authMode = isSignup ? "login" : "signup";
      renderAuthModalBody();
    });

    document.getElementById("authForm").addEventListener("submit", async (e) => {
      e.preventDefault();
      const errEl = document.getElementById("authError");
      errEl.hidden = true;
      try {
        const email = document.getElementById("authEmail").value.trim();
        const password = document.getElementById("authPassword").value;
        const data = isSignup
          ? await api.signup({
              full_name: document.getElementById("authName").value.trim(),
              email,
              password,
              preferred_language: "en",
            })
          : await api.login({ email, password });

        api.saveSession(data);
        state.user = data.user;
        updateGreetingAndAvatar();
        closeOverlays();
        showToast(`Welcome, ${data.user.full_name.split(" ")[0]}!`);
      } catch (err) {
        errEl.textContent = err.message;
        errEl.hidden = false;
      }
    });
  }

  function openInfoModal(mode) {
    closeAllPopovers();
    openBackdrop();
    document.getElementById("infoModal").hidden = false;
    const title = document.getElementById("infoModalTitle");
    const body = document.getElementById("infoModalBody");
    if (mode === "disclaimer") {
      title.textContent = "Legal Disclaimer & Safety";
      body.innerHTML = `
        <div class="modal-form">
          <p class="law-desc" style="margin:0;">
            LowZAI provides general Indian legal information grounded in public statutes and official government notifications. It is <strong>not</strong> professional legal advice or representation.
          </p>
          <p class="law-desc" style="margin:0;">
            Always verify state-specific amendments or ongoing cases on <strong>indiacode.nic.in</strong>, <strong>morth.nic.in</strong>, or with a qualified advocate.
          </p>
        </div>`;
    } else {
      title.textContent = "Assistant Preferences";
      body.innerHTML = `
        <div class="modal-form">
          <label class="field-label">Default Jurisdiction
            <select class="select-input" id="settingsJurisdiction">
              ${["India", "Delhi", "Maharashtra", "Karnataka", "Uttar Pradesh", "Tamil Nadu", "Gujarat"]
                .map((j) => `<option value="${j}" ${j === state.jurisdiction ? "selected" : ""}>${j}</option>`)
                .join("")}
            </select>
          </label>
          <button type="button" class="pill-btn-dark" id="saveSettingsBtn" style="justify-content:center;">Save Preferences</button>
        </div>`;
      document.getElementById("saveSettingsBtn").addEventListener("click", () => {
        state.jurisdiction = document.getElementById("settingsJurisdiction").value;
        document.getElementById("selectedJurisdictionLabel").textContent = state.jurisdiction;
        closeOverlays();
        showToast(`Jurisdiction set to ${state.jurisdiction}`);
      });
    }
  }

  // Event Wiring
  function bindEvents() {
    document.getElementById("brandHomeBtn").addEventListener("click", () => switchView("home"));

    document.querySelectorAll(".rail-btn[data-view]").forEach((btn) => {
      btn.addEventListener("click", () => switchView(btn.dataset.view));
    });

    document.getElementById("historyDrawerBtn").addEventListener("click", openHistoryDrawer);
    document.getElementById("searchThreadBtn").addEventListener("click", openSearchModal);
    document.getElementById("newThreadBtn").addEventListener("click", startNewThread);
    document.getElementById("authBtn").addEventListener("click", openAuthModal);
    document.getElementById("disclaimerBtn").addEventListener("click", () => openInfoModal("disclaimer"));
    document.getElementById("settingsBtn").addEventListener("click", () => openInfoModal("settings"));

    document.getElementById("mobileMenuBtn").addEventListener("click", () => {
      openBackdrop();
      document.querySelector(".icon-rail").classList.add("is-mobile-open");
    });

    document.getElementById("backdrop").addEventListener("click", closeOverlays);
    document.querySelectorAll("[data-close]").forEach((btn) => {
      btn.addEventListener("click", closeOverlays);
    });

    // Popovers
    document.getElementById("modelDropdownBtn").addEventListener("click", (e) => {
      e.stopPropagation();
      togglePopover("modelDropdownBtn", "modelDropdownMenu");
    });
    document.querySelectorAll("#modelDropdownMenu .menu-item").forEach((item) => {
      item.addEventListener("click", () => {
        document.querySelectorAll("#modelDropdownMenu .menu-item").forEach((m) => m.classList.remove("is-selected"));
        item.classList.add("is-selected");
        state.module = item.dataset.module;
        state.moduleLabel = item.querySelector("strong").textContent;
        document.getElementById("selectedModelLabel").textContent = state.moduleLabel;
        closeAllPopovers();
      });
    });

    document.getElementById("jurisdictionBtn").addEventListener("click", (e) => {
      e.stopPropagation();
      togglePopover("jurisdictionBtn", "jurisdictionMenu");
    });
    document.querySelectorAll("#jurisdictionMenu .menu-item").forEach((item) => {
      item.addEventListener("click", () => {
        document.querySelectorAll("#jurisdictionMenu .menu-item").forEach((m) => m.classList.remove("is-selected"));
        item.classList.add("is-selected");
        state.jurisdiction = item.dataset.jurisdiction;
        document.getElementById("selectedJurisdictionLabel").textContent = state.jurisdiction;
        closeAllPopovers();
      });
    });

    document.getElementById("styleDropdownBtn").addEventListener("click", (e) => {
      e.stopPropagation();
      togglePopover("styleDropdownBtn", "styleDropdownMenu");
    });
    document.querySelectorAll("#styleDropdownMenu .menu-item").forEach((item) => {
      item.addEventListener("click", () => {
        document.querySelectorAll("#styleDropdownMenu .menu-item").forEach((m) => m.classList.remove("is-selected"));
        item.classList.add("is-selected");
        state.style = item.dataset.style;
        document.getElementById("selectedStyleLabel").textContent = state.style;
        closeAllPopovers();
      });
    });

    document.addEventListener("click", closeAllPopovers);

    // Citation toggle switch (live updates thread)
    document.getElementById("citationToggle").addEventListener("change", (e) => {
      state.showCitations = e.target.checked;
      renderThread();
      showToast(state.showCitations ? "Citations enabled" : "Citations hidden");
    });

    // File attach
    const attachInput = document.getElementById("attachFileInput");
    document.getElementById("attachBtn").addEventListener("click", () => attachInput.click());
    attachInput.addEventListener("change", () => {
      const file = attachInput.files?.[0];
      if (!file) return;
      const reader = new FileReader();
      reader.onload = () => {
        state.attachedName = file.name;
        state.attachedText = String(reader.result || "");
        const row = document.getElementById("attachedChipRow");
        row.hidden = false;
        row.innerHTML = `<span class="attached-chip">📎 ${esc(file.name)} <button type="button" id="removeAttachBtn" aria-label="Remove attachment">×</button></span>`;
        document.getElementById("removeAttachBtn").addEventListener("click", clearAttachment);
      };
      reader.readAsText(file);
    });

    // Prompt form & auto-resize textarea
    const textarea = document.getElementById("promptInput");
    textarea.addEventListener("input", () => {
      textarea.style.height = "auto";
      textarea.style.height = `${Math.min(textarea.scrollHeight, 160)}px`;
    });
    textarea.addEventListener("keydown", (e) => {
      if (e.key === "Enter" && !e.shiftKey) {
        e.preventDefault();
        submitQuestion(textarea.value);
      }
    });

    document.getElementById("chatForm").addEventListener("submit", (e) => {
      e.preventDefault();
      submitQuestion(textarea.value);
    });

    // Example prompt cards
    document.querySelectorAll(".example-card").forEach((card) => {
      card.addEventListener("click", () => {
        submitQuestion(card.dataset.prompt);
      });
    });

    // Live explorer search inputs
    document.getElementById("trafficSearchInput").addEventListener("input", loadTrafficExplorer);
    document.getElementById("trafficVehicleSelect").addEventListener("change", loadTrafficExplorer);
    document.getElementById("lawsSearchInput").addEventListener("input", loadIndianExplorer);
    document.getElementById("globalSearchInput").addEventListener("input", (e) => {
      runGlobalSearch(e.target.value);
    });

    // Keyboard shortcuts
    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape") {
        closeAllPopovers();
        closeOverlays();
      }
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        openSearchModal();
      }
    });
  }

  // Initialize
  updateGreetingAndAvatar();
  bindEvents();
})();
