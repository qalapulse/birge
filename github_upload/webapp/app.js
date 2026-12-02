const tg = window.Telegram ? window.Telegram.WebApp : null;
if (tg) {
    tg.ready();
    tg.expand();
}

const state = {
    vacancies: [],
    selectedFormat: "",
    selectedCategory: "",
    search: "",
    activeVacancyId: null,
};

const el = {
    fontToggle: document.getElementById("fontToggle"),
    searchInput: document.getElementById("searchInput"),
    formatChips: document.getElementById("formatChips"),
    categorySelect: document.getElementById("categorySelect"),
    statusText: document.getElementById("statusText"),
    vacancyList: document.getElementById("vacancyList"),
    detailModal: document.getElementById("detailModal"),
    closeDetail: document.getElementById("closeDetail"),
    detailBody: document.getElementById("detailBody"),
    tabApply: document.getElementById("tabApply"),
    tabAsk: document.getElementById("tabAsk"),
    applyForm: document.getElementById("applyForm"),
    askForm: document.getElementById("askForm"),
    applyPhone: document.getElementById("applyPhone"),
    applyMessage: document.getElementById("applyMessage"),
    askQuestion: document.getElementById("askQuestion"),
    formFeedback: document.getElementById("formFeedback"),
};

function escapeHtml(str) {
    return String(str || "")
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;");
}

function getTelegramUser() {
    if (tg && tg.initDataUnsafe && tg.initDataUnsafe.user) {
        const u = tg.initDataUnsafe.user;
        return {
            user_id: u.id,
            user_name: [u.first_name, u.last_name].filter(Boolean).join(" "),
            username: u.username || "",
        };
    }
    return {
        user_id: 0,
        user_name: "Тест қолданушы",
        username: "",
    };
}

async function loadVacancies() {
    el.statusText.textContent = "Жүктелуде...";
    const params = new URLSearchParams();
    if (state.selectedFormat) params.set("format", state.selectedFormat);
    if (state.selectedCategory) params.set("category", state.selectedCategory);
    if (state.search) params.set("q", state.search);

    try {
        const res = await fetch(`/api/vacancies?${params.toString()}`);
        const data = await res.json();
        state.vacancies = data.vacancies || [];
        renderVacancies();
    } catch (err) {
        el.statusText.textContent = "Деректерді жүктеу қатесі орын алды.";
    }
}

function renderVacancies() {
    if (!state.vacancies.length) {
        el.statusText.textContent = "Бос орындар табылмады.";
        el.vacancyList.innerHTML = "";
        return;
    }

    el.statusText.textContent = `Табылған бос орындар: ${state.vacancies.length}`;
    el.vacancyList.innerHTML = state.vacancies
        .map(
            (v) => `
            <article class="vacancy-card" data-id="${v.id}">
                <div class="card-title">${escapeHtml(v.title)}</div>
                <div class="card-salary">${escapeHtml(v.salary)}</div>
                <div class="card-meta">
                    🏢 ${escapeHtml(v.company)} · 📍 ${escapeHtml(v.city)}<br>
                    🕒 ${escapeHtml(v.work_format)} · ${escapeHtml(v.category)}
                </div>
                <div class="a11y-badge">♿ ${escapeHtml(v.accessibility)}</div>
                <button class="card-open-btn" type="button">Толығырақ көру / Хабарласу</button>
            </article>
        `
        )
        .join("");

    document.querySelectorAll(".vacancy-card").forEach((card) => {
        card.addEventListener("click", () => {
            const id = Number(card.dataset.id);
            openVacancyDetail(id);
        });
    });
}

function openVacancyDetail(id) {
    const v = state.vacancies.find((item) => item.id === id);
    if (!v) return;

    state.activeVacancyId = id;
    el.formFeedback.className = "feedback hidden";
    el.applyForm.reset();
    el.askForm.reset();

    el.detailBody.innerHTML = `
        <h2 class="card-title">${escapeHtml(v.title)}</h2>
        <div class="card-salary">${escapeHtml(v.salary)}</div>
        <div class="card-meta">
            🏢 <b>${escapeHtml(v.company)}</b><br>
            📂 ${escapeHtml(v.category)}<br>
            🕒 ${escapeHtml(v.work_format)}<br>
            📍 ${escapeHtml(v.city)}
        </div>
        <div class="a11y-badge">♿ Қолжетімділік: ${escapeHtml(v.accessibility)}</div>
        <div class="detail-section"><b>📝 Сипаттама:</b>\n${escapeHtml(v.description)}</div>
        <div class="detail-section"><b>📞 Байланыс:</b> ${escapeHtml(v.contact)}</div>
    `;

    el.detailModal.classList.remove("hidden");
}

function showFeedback(message, isSuccess) {
    el.formFeedback.textContent = message;
    el.formFeedback.className = `feedback ${isSuccess ? "success" : "error"}`;
}

el.fontToggle.addEventListener("click", () => {
    document.documentElement.classList.toggle("large-font");
});

let searchTimer = null;
el.searchInput.addEventListener("input", (e) => {
    clearTimeout(searchTimer);
    searchTimer = setTimeout(() => {
        state.search = e.target.value.trim();
        loadVacancies();
    }, 250);
});

el.formatChips.addEventListener("click", (e) => {
    const btn = e.target.closest(".chip");
    if (!btn) return;
    document.querySelectorAll(".chip").forEach((c) => c.classList.remove("active"));
    btn.classList.add("active");
    state.selectedFormat = btn.dataset.format || "";
    loadVacancies();
});

el.categorySelect.addEventListener("change", (e) => {
    state.selectedCategory = e.target.value;
    loadVacancies();
});

el.closeDetail.addEventListener("click", () => {
    el.detailModal.classList.add("hidden");
});

el.tabApply.addEventListener("click", () => {
    el.tabApply.classList.add("active");
    el.tabAsk.classList.remove("active");
    el.applyForm.classList.remove("hidden");
    el.askForm.classList.add("hidden");
});

el.tabAsk.addEventListener("click", () => {
    el.tabAsk.classList.add("active");
    el.tabApply.classList.remove("active");
    el.askForm.classList.remove("hidden");
    el.applyForm.classList.add("hidden");
});

el.applyForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    const user = getTelegramUser();
    if (!user.user_id) {
        showFeedback("Өтініш жіберу үшін қосымшаны Telegram бот арқылы ашыңыз.", false);
        return;
    }

    const res = await fetch("/api/apply", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
            vacancy_id: state.activeVacancyId,
            user_id: user.user_id,
            user_name: user.user_name,
            username: user.username,
            phone: el.applyPhone.value.trim(),
            message: el.applyMessage.value.trim(),
        }),
    });
    const data = await res.json();
    if (data.ok) {
        showFeedback("✅ Өтінішіңіз әкімшіге жіберілді! Жауап ботқа келеді.", true);
    } else {
        showFeedback(data.error || "Қате орын алды", false);
    }
});

el.askForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    const user = getTelegramUser();
    if (!user.user_id) {
        showFeedback("Сұрақ қою үшін қосымшаны Telegram бот арқылы ашыңыз.", false);
        return;
    }

    const res = await fetch("/api/ask", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
            vacancy_id: state.activeVacancyId,
            user_id: user.user_id,
            user_name: user.user_name,
            username: user.username,
            question: el.askQuestion.value.trim(),
        }),
    });
    const data = await res.json();
    if (data.ok) {
        showFeedback("✅ Сұрағыңыз әкімшіге жіберілді! Жауап ботқа келеді.", true);
        el.askForm.reset();
    } else {
        showFeedback(data.error || "Қате орын алды", false);
    }
});

loadVacancies();
