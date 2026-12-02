from aiogram.types import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    KeyboardButton,
    ReplyKeyboardMarkup,
    WebAppInfo,
)

CATEGORIES = [
    "💻 IT және бағдарламалау",
    "🎨 Дизайн және контент",
    "🎧 Қолдау қызметі / Call-орталық",
    "📊 Бухгалтерия және құжаттар",
    "🏢 Кеңсе / Әкімшілік",
    "📦 Басқа сала",
]

WORK_FORMATS = [
    "🏠 Қашықтан (Удалённо)",
    "🔄 Гибрид",
    "🏢 Кеңседе",
]

STATUS_LABELS = {
    "new": "⏳ Қаралуда",
    "reviewed": "👀 Қаралды",
    "accepted": "✅ Шақырылды",
    "rejected": "❌ Бас тартылды",
}


def main_menu_kb(
    is_admin: bool = False, webapp_url: str = ""
) -> ReplyKeyboardMarkup:
    rows = [
        [
            KeyboardButton(text="💼 Барлық бос орындар"),
            KeyboardButton(text="🔍 Сүзгі бойынша іздеу"),
        ],
        [
            KeyboardButton(text="📝 Менің түйіндемем"),
            KeyboardButton(text="📩 Менің өтініштерім"),
        ],
        [KeyboardButton(text="ℹ️ Анықтама / Көмек")],
    ]
    if is_admin:
        rows.append([KeyboardButton(text="🛠 Админ панелі")])
    return ReplyKeyboardMarkup(keyboard=rows, resize_keyboard=True)


def open_app_inline_kb(webapp_url: str) -> InlineKeyboardMarkup | None:
    if not webapp_url.startswith("https://"):
        return None
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="📱 Қосымшаға өту",
                    web_app=WebAppInfo(url=webapp_url),
                )
            ]
        ]
    )


def cancel_kb() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text="❌ Болдырмау")]],
        resize_keyboard=True,
    )


def admin_menu_kb() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [
                KeyboardButton(text="➕ Жұмыс қосу"),
                KeyboardButton(text="📋 Жұмыстарды басқару"),
            ],
            [
                KeyboardButton(text="📬 Келген өтініштер"),
                KeyboardButton(text="❓ Келген сұрақтар"),
            ],
            [
                KeyboardButton(text="📊 Статистика"),
                KeyboardButton(text="🔙 Басты мәзір"),
            ],
        ],
        resize_keyboard=True,
    )


def vacancy_actions_kb(
    vacancy_id: int,
    index: int,
    total: int,
    filter_key: str = "all",
) -> InlineKeyboardMarkup:
    buttons: list[list[InlineKeyboardButton]] = [
        [
            InlineKeyboardButton(
                text="✅ Өтініш жіберу (Отклик)",
                callback_data=f"apply:{vacancy_id}",
            ),
            InlineKeyboardButton(
                text="💬 Сұрақ қою",
                callback_data=f"ask:{vacancy_id}",
            ),
        ]
    ]

    nav_row: list[InlineKeyboardButton] = []
    if index > 0:
        nav_row.append(
            InlineKeyboardButton(
                text="⬅️ Алдыңғы",
                callback_data=f"vpage:{filter_key}:{index - 1}",
            )
        )
    nav_row.append(
        InlineKeyboardButton(
            text=f"{index + 1} / {total}",
            callback_data="noop",
        )
    )
    if index < total - 1:
        nav_row.append(
            InlineKeyboardButton(
                text="Келесі ➡️",
                callback_data=f"vpage:{filter_key}:{index + 1}",
            )
        )
    buttons.append(nav_row)

    return InlineKeyboardMarkup(inline_keyboard=buttons)


def filter_menu_kb() -> InlineKeyboardMarkup:
    rows: list[list[InlineKeyboardButton]] = [
        [InlineKeyboardButton(text="— Жұмыс форматы бойынша —", callback_data="noop")]
    ]
    for idx, fmt in enumerate(WORK_FORMATS):
        rows.append(
            [InlineKeyboardButton(text=fmt, callback_data=f"flt_fmt:{idx}")]
        )

    rows.append([InlineKeyboardButton(text="— Санат бойынша —", callback_data="noop")])
    for idx, cat in enumerate(CATEGORIES):
        rows.append(
            [InlineKeyboardButton(text=cat, callback_data=f"flt_cat:{idx}")]
        )

    return InlineKeyboardMarkup(inline_keyboard=rows)


def category_choice_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=cat, callback_data=f"add_cat:{idx}")]
            for idx, cat in enumerate(CATEGORIES)
        ]
    )


def format_choice_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=fmt, callback_data=f"add_fmt:{idx}")]
            for idx, fmt in enumerate(WORK_FORMATS)
        ]
    )


def admin_vacancy_manage_kb(vacancy_id: int, is_active: int) -> InlineKeyboardMarkup:
    toggle_text = "⏸ Жабу (Белсенді емес)" if is_active else "▶️ Ашу (Белсенді ету)"
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text=toggle_text, callback_data=f"adm_toggle:{vacancy_id}"
                ),
                InlineKeyboardButton(
                    text="🗑 Өшіру", callback_data=f"adm_del:{vacancy_id}"
                ),
            ]
        ]
    )


def admin_reply_kb(
    user_id: int,
    vacancy_id: int,
    app_id: int | None = None,
    inquiry_id: int | None = None,
) -> InlineKeyboardMarkup:
    rows: list[list[InlineKeyboardButton]] = [
        [
            InlineKeyboardButton(
                text="✉️ Кандидатқа жауап беру",
                callback_data=f"adm_reply:{user_id}:{vacancy_id}:{inquiry_id or 0}",
            )
        ]
    ]
    if app_id:
        rows.append(
            [
                InlineKeyboardButton(
                    text="✅ Шақыру",
                    callback_data=f"app_status:{app_id}:accepted:{user_id}:{vacancy_id}",
                ),
                InlineKeyboardButton(
                    text="❌ Бас тарту",
                    callback_data=f"app_status:{app_id}:rejected:{user_id}:{vacancy_id}",
                ),
            ]
        )
    return InlineKeyboardMarkup(inline_keyboard=rows)


def user_reply_vacancy_kb(vacancy_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="💬 Қайта жауап жазу",
                    callback_data=f"ask:{vacancy_id}",
                )
            ]
        ]
    )
