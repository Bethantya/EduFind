(() => {
  "use strict";

  const state = {
    query: "",
    mode: "hybrid",
    topic: "Semua",
    page: 1,
    pageSize: 10,
    stats: null,
    currentDrawerUrl: "",
  };

  const els = {
    body: document.body,
    heroForm: document.getElementById("heroSearchForm"),
    heroInput: document.getElementById("heroQueryInput"),
    heroClearBtn: document.getElementById("heroClearBtn"),
    headerForm: document.getElementById("headerSearchForm"),
    headerInput: document.getElementById("headerQueryInput"),
    headerClearBtn: document.getElementById("headerClearBtn"),
    topHeader: document.getElementById("topHeader"),
    brandHomeBtn: document.getElementById("brandHomeBtn"),
    suggestionsList: document.getElementById("suggestionsList"),
    corpusStatsText: document.getElementById("corpusStatsText"),
    footerBackendInfo: document.getElementById("footerBackendInfo"),
    resultsSection: document.getElementById("resultsSection"),
    topicFilters: document.getElementById("topicFilters"),
    resultsMeta: document.getElementById("resultsMeta"),
    resultsList: document.getElementById("resultsList"),
    pagination: document.getElementById("pagination"),
    modeButtons: Array.from(document.querySelectorAll(".mode-btn")),
    drawerBackdrop: document.getElementById("drawerBackdrop"),
    detailDrawer: document.getElementById("detailDrawer"),
    drawerCloseBtn: document.getElementById("drawerCloseBtn"),
    drawerDocId: document.getElementById("drawerDocId"),
    drawerDate: document.getElementById("drawerDate"),
    drawerTopics: document.getElementById("drawerTopics"),
    drawerTitle: document.getElementById("drawerTitle"),
    drawerUrlRow: document.getElementById("drawerUrlRow"),
    drawerContent: document.getElementById("drawerContent"),
    drawerExternalLink: document.getElementById("drawerExternalLink"),
    drawerCopyBtn: document.getElementById("drawerCopyBtn"),
  };

  function escapeHtml(value) {
    return String(value || "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function extractDomain(rawUrl) {
    if (!rawUrl) return "Dokumen Internal";
    try {
      const parsed = new URL(rawUrl);
      return parsed.hostname.replace(/^www\./, "");
    } catch {
      return rawUrl;
    }
  }

  function highlightTerms(text, query) {
    const escaped = escapeHtml(text);
    const terms = Array.from(
      new Set(
        (query || "")
          .toLowerCase()
          .match(/[a-z0-9]+/g) || []
      )
    ).filter((t) => t.length >= 2);

    if (!terms.length) return escaped;

    const pattern = new RegExp(
      `(${terms.map((t) => t.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")).join("|")})`,
      "gi"
    );
    return escaped.replace(pattern, "<mark>$1</mark>");
  }

  function setViewState(view) {
    els.body.dataset.state = view;
    const isResults = view === "results";
    els.resultsSection.hidden = !isResults;
    els.topHeader.setAttribute("aria-hidden", String(!isResults));
  }

  function syncInputs(value) {
    els.heroInput.value = value;
    els.headerInput.value = value;
    const hasText = value.trim().length > 0;
    els.heroClearBtn.hidden = !hasText;
    els.headerClearBtn.hidden = !hasText;
  }

  function syncModeButtons() {
    els.modeButtons.forEach((btn) => {
      btn.classList.toggle("is-active", btn.dataset.mode === state.mode);
    });
  }

  function syncUrlParams(push = true) {
    const params = new URLSearchParams();
    if (state.query.trim()) {
      params.set("q", state.query.trim());
      params.set("mode", state.mode);
      if (state.topic && state.topic !== "Semua") {
        params.set("topic", state.topic);
      }
      if (state.page > 1) {
        params.set("page", String(state.page));
      }
    }
    const nextUrl = params.toString() ? `?${params.toString()}` : window.location.pathname;
    if (push) {
      window.history.pushState({ ...state }, "", nextUrl);
    } else {
      window.history.replaceState({ ...state }, "", nextUrl);
    }
  }

  function renderSuggestions(queries) {
    els.suggestionsList.innerHTML = "";
    (queries || []).forEach((q) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "suggestion-chip";
      btn.textContent = q;
      btn.addEventListener("click", () => {
        state.query = q;
        state.topic = "Semua";
        state.page = 1;
        syncInputs(q);
        executeSearch(true);
      });
      els.suggestionsList.appendChild(btn);
    });
  }

  function renderTopicFilters() {
    const topics = state.stats?.topics || [];
    const items = [{ name: "Semua", count: state.stats?.total_documents || 0 }, ...topics.slice(0, 6)];
    els.topicFilters.innerHTML = "";

    items.forEach((item) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "filter-pill";
      if (state.topic.toLowerCase() === item.name.toLowerCase()) {
        btn.classList.add("is-active");
      }
      btn.textContent = item.name === "Semua" ? "Semua" : `${item.name} (${item.count})`;
      btn.addEventListener("click", () => {
        if (state.topic === item.name) return;
        state.topic = item.name;
        state.page = 1;
        executeSearch(true);
      });
      els.topicFilters.appendChild(btn);
    });
  }

  function renderSkeletons() {
    els.resultsMeta.textContent = "Mencari dokumen relevan...";
    els.pagination.innerHTML = "";
    els.resultsList.innerHTML = Array.from({ length: 4 })
      .map(
        () => `
        <div class="skeleton-card" aria-hidden="true">
          <div class="skeleton-line skeleton-line--sm"></div>
          <div class="skeleton-line skeleton-line--title"></div>
          <div class="skeleton-line skeleton-line--full"></div>
          <div class="skeleton-line skeleton-line--mid"></div>
        </div>`
      )
      .join("");
  }

  function renderResults(payload) {
    const { total_results, elapsed_ms, mode, results, page, total_pages } = payload;
    const modeLabel = mode.toUpperCase();
    els.resultsMeta.innerHTML = `Menampilkan <strong>${total_results}</strong> hasil (${elapsed_ms} ms) &middot; <strong>${escapeHtml(modeLabel)}</strong>`;

    if (!results || results.length === 0) {
      els.resultsList.innerHTML = `
        <div class="empty-state">
          <svg width="36" height="36" viewBox="0 0 24 24" fill="none" aria-hidden="true">
            <circle cx="11" cy="11" r="7" stroke="#134686" stroke-width="1.8" />
            <path d="M16.5 16.5L21 21" stroke="#ED3F27" stroke-width="2" stroke-linecap="round" />
          </svg>
          <h3>Tidak ada hasil yang cocok</h3>
          <p>Coba gunakan kata kunci yang lebih umum atau ubah kategori filter di atas.</p>
          <button type="button" class="btn-secondary" id="resetFilterBtn">Reset Filter</button>
        </div>
      `;
      const resetBtn = document.getElementById("resetFilterBtn");
      if (resetBtn) {
        resetBtn.addEventListener("click", () => {
          state.topic = "Semua";
          state.page = 1;
          executeSearch(true);
        });
      }
      els.pagination.innerHTML = "";
      return;
    }

    const maxScore = Math.max(...results.map((r) => r.score || 0), 0.0001);
    els.resultsList.innerHTML = "";

    results.forEach((doc) => {
      const card = document.createElement("article");
      const isTop = doc.rank === 1;
      card.className = `result-card${isTop ? " result-card--top" : ""}`;

      const domain = extractDomain(doc.url);
      const ratioPct = Math.max(12, Math.min(100, Math.round((doc.score / maxScore) * 100)));
      const topicTags = (doc.topics || [])
        .slice(0, 3)
        .map((t) => `<span class="topic-tag">${escapeHtml(t)}</span>`)
        .join("");

      card.innerHTML = `
        <div class="result-meta-top">
          <div class="result-source">
            <span class="doc-id-badge">${escapeHtml(doc.doc_id)}</span>
            <span class="source-domain" title="${escapeHtml(doc.url)}">${escapeHtml(domain)}</span>
          </div>
          <div class="result-badges">
            ${isTop ? '<span class="top-rank-badge">Paling Relevan</span>' : ""}
            ${topicTags}
          </div>
        </div>
        <h2 class="result-title">
          <button type="button" class="result-title-btn">${escapeHtml(doc.title)}</button>
        </h2>
        <p class="result-snippet">${highlightTerms(doc.snippet, state.query)}</p>
        <div class="result-footer">
          <div class="score-wrap" title="Skor relevansi ${escapeHtml(doc.method)}">
            <span>Skor ${doc.score}</span>
            <span class="score-bar" aria-hidden="true">
              <span class="score-bar-fill" style="width: ${ratioPct}%"></span>
            </span>
          </div>
          <div class="result-actions">
            <button type="button" class="action-link js-open-detail">Baca Ringkasan</button>
            ${
              doc.url
                ? `<a class="action-link" href="${escapeHtml(doc.url)}" target="_blank" rel="noopener noreferrer">
                     Situs Resmi
                     <svg width="13" height="13" viewBox="0 0 24 24" fill="none" aria-hidden="true">
                       <path d="M7 17L17 7M17 7H9M17 7V15" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" />
                     </svg>
                   </a>`
                : ""
            }
          </div>
        </div>
      `;

      const openHandler = () => openDocumentDrawer(doc.doc_id);
      card.querySelector(".result-title-btn").addEventListener("click", openHandler);
      card.querySelector(".js-open-detail").addEventListener("click", openHandler);

      els.resultsList.appendChild(card);
    });

    renderPagination(page, total_pages);
  }

  function renderPagination(currentPage, totalPages) {
    els.pagination.innerHTML = "";
    if (!totalPages || totalPages <= 1) return;

    const addBtn = (label, targetPage, disabled = false, active = false) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = `page-btn${active ? " is-active" : ""}`;
      btn.textContent = label;
      btn.disabled = disabled;
      if (!disabled && !active) {
        btn.addEventListener("click", () => {
          state.page = targetPage;
          executeSearch(true);
          window.scrollTo({ top: 0, behavior: "smooth" });
        });
      }
      els.pagination.appendChild(btn);
    };

    addBtn("‹", currentPage - 1, currentPage <= 1);
    const startPage = Math.max(1, currentPage - 2);
    const endPage = Math.min(totalPages, startPage + 4);
    for (let p = startPage; p <= endPage; p += 1) {
      addBtn(String(p), p, false, p === currentPage);
    }
    addBtn("›", currentPage + 1, currentPage >= totalPages);
  }

  async function executeSearch(pushHistory = true) {
    const trimmed = state.query.trim();
    if (!trimmed) {
      setViewState("home");
      syncUrlParams(pushHistory);
      return;
    }

    setViewState("results");
    syncModeButtons();
    renderTopicFilters();
    renderSkeletons();
    syncUrlParams(pushHistory);

    const qs = new URLSearchParams({
      q: trimmed,
      mode: state.mode,
      topic: state.topic === "Semua" ? "" : state.topic,
      page: String(state.page),
      page_size: String(state.pageSize),
    });

    try {
      const res = await fetch(`/api/search?${qs.toString()}`);
      if (!res.ok) throw new Error("Gagal mengambil hasil pencarian");
      const data = await res.json();
      renderResults(data);
    } catch (err) {
      els.resultsList.innerHTML = `
        <div class="empty-state">
          <h3>Terjadi kendala saat mencari</h3>
          <p>${escapeHtml(err.message)}</p>
        </div>
      `;
    }
  }

  async function openDocumentDrawer(docId) {
    els.drawerBackdrop.hidden = false;
    els.detailDrawer.hidden = false;
    els.drawerDocId.textContent = docId;
    els.drawerDate.textContent = "";
    els.drawerTitle.textContent = "Memuat dokumen...";
    els.drawerTopics.innerHTML = "";
    els.drawerUrlRow.textContent = "";
    els.drawerContent.textContent = "";
    els.drawerCopyBtn.textContent = "Salin Tautan";

    try {
      const res = await fetch(`/api/document/${encodeURIComponent(docId)}`);
      if (!res.ok) throw new Error("Dokumen tidak ditemukan");
      const doc = await res.json();

      state.currentDrawerUrl = doc.url || "";
      els.drawerDocId.textContent = doc.doc_id;
      els.drawerDate.textContent = doc.date_collected
        ? `Diambil: ${doc.date_collected}`
        : "";
      els.drawerTitle.textContent = doc.title;
      els.drawerUrlRow.textContent = doc.url || "URL sumber tidak tersedia";
      els.drawerContent.textContent = doc.content || "Konten tidak tersedia.";

      els.drawerTopics.innerHTML = (doc.topics || [])
        .map((t) => `<span class="topic-tag">${escapeHtml(t)}</span>`)
        .join("");

      if (doc.url) {
        els.drawerExternalLink.href = doc.url;
        els.drawerExternalLink.hidden = false;
        els.drawerCopyBtn.hidden = false;
      } else {
        els.drawerExternalLink.hidden = true;
        els.drawerCopyBtn.hidden = true;
      }
    } catch (err) {
      els.drawerTitle.textContent = "Gagal memuat dokumen";
      els.drawerContent.textContent = err.message;
    }
  }

  function closeDocumentDrawer() {
    els.detailDrawer.hidden = true;
    els.drawerBackdrop.hidden = true;
  }

  async function loadStats() {
    try {
      const res = await fetch("/api/stats");
      if (!res.ok) return;
      const stats = await res.json();
      state.stats = stats;
      const count = stats.total_documents ?? 0;
      els.corpusStatsText.textContent = `${count} dokumen terindeks • Siap dicari`;
      renderSuggestions(stats.suggested_queries || []);

      if (stats.backends) {
        els.footerBackendInfo.textContent = `BM25 (${stats.backends.bm25}) · Dense (${stats.backends.dense})`;
      }
      if (els.body.dataset.state === "results") {
        renderTopicFilters();
      }
    } catch {
      els.corpusStatsText.textContent = "Indeks siap digunakan";
    }
  }

  function handleFormSubmit(inputEl, event) {
    event.preventDefault();
    const val = inputEl.value.trim();
    state.query = val;
    state.page = 1;
    syncInputs(val);
    executeSearch(true);
  }

  function bindEvents() {
    els.heroForm.addEventListener("submit", (e) => handleFormSubmit(els.heroInput, e));
    els.headerForm.addEventListener("submit", (e) => handleFormSubmit(els.headerInput, e));

    [
      [els.heroInput, els.heroClearBtn],
      [els.headerInput, els.headerClearBtn],
    ].forEach(([input, clearBtn]) => {
      input.addEventListener("input", () => {
        syncInputs(input.value);
      });
      clearBtn.addEventListener("click", () => {
        syncInputs("");
        input.focus();
      });
    });

    els.modeButtons.forEach((btn) => {
      btn.addEventListener("click", () => {
        const nextMode = btn.dataset.mode;
        if (!nextMode || nextMode === state.mode) return;
        state.mode = nextMode;
        state.page = 1;
        syncModeButtons();
        if (els.body.dataset.state === "results" && state.query.trim()) {
          executeSearch(true);
        }
      });
    });

    els.brandHomeBtn.addEventListener("click", () => {
      state.query = "";
      state.topic = "Semua";
      state.page = 1;
      syncInputs("");
      setViewState("home");
      syncUrlParams(true);
      els.heroInput.focus();
    });

    els.drawerCloseBtn.addEventListener("click", closeDocumentDrawer);
    els.drawerBackdrop.addEventListener("click", closeDocumentDrawer);

    els.drawerCopyBtn.addEventListener("click", async () => {
      if (!state.currentDrawerUrl) return;
      try {
        await navigator.clipboard.writeText(state.currentDrawerUrl);
        els.drawerCopyBtn.textContent = "Tautan Disalin!";
        setTimeout(() => {
          els.drawerCopyBtn.textContent = "Salin Tautan";
        }, 1600);
      } catch {
        els.drawerCopyBtn.textContent = "Gagal Menyalin";
      }
    });

    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape" && !els.detailDrawer.hidden) {
        closeDocumentDrawer();
        return;
      }
      if (
        e.key === "/" &&
        document.activeElement.tagName !== "INPUT" &&
        document.activeElement.tagName !== "TEXTAREA"
      ) {
        e.preventDefault();
        const target =
          els.body.dataset.state === "results" ? els.headerInput : els.heroInput;
        target.focus();
      }
    });

    window.addEventListener("popstate", () => {
      hydrateFromUrl(false);
    });
  }

  function hydrateFromUrl(execute = true) {
    const params = new URLSearchParams(window.location.search);
    const q = params.get("q") || "";
    const mode = params.get("mode") || "hybrid";
    const topic = params.get("topic") || "Semua";
    const page = Math.max(1, parseInt(params.get("page") || "1", 10) || 1);

    state.query = q;
    state.mode = ["hybrid", "bm25", "dense"].includes(mode) ? mode : "hybrid";
    state.topic = topic;
    state.page = page;

    syncInputs(q);
    syncModeButtons();

    if (q.trim() && execute) {
      executeSearch(false);
    } else if (!q.trim()) {
      setViewState("home");
    }
  }

  bindEvents();
  loadStats();
  hydrateFromUrl(true);
})();
