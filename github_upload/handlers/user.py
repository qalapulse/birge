import html
from aiogram import Bot, F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from config import Config
from database import Database
from keyboards import (
    CATEGORIES,
    STATUS_LABELS,
    WORK_FORMATS,
    admin_reply_kb,
    cancel_kb,
    filter_menu_kb,
    main_menu_kb,
    vacancy_actions_kb,
)
from states import ApplyVacancy, AskQuestion, ResumeSetup

router = Router()


def format_vacancy_card(v: dict) -> str:
    return (
        f"💼 <b>{html.escape(v['title'])}</b>\n"
        f"🏢 Компания: <b>{html.escape(v['company'])}</b>\n"
        f"📂 Санат: {html.escape(v['category'])}\n"
        f"🕒 Формат: {html.escape(v['work_format'])}\n"
        f"📍 Қала: {html.escape(v['city'])}\n"
        f"💰 Жалақы: <b>{html.escape(v['salary'])}</b>\n\n"
        f"♿ <b>Қолжетімділік жағдайлары:</b>\n{html.escape(v['accessibility'])}\n\n"
        f"📝 <b>Сипаттама:</b>\n{html.escape(v['description'])}\n\n"
        f"📞 <b>Байланыс:</b> {html.escape(v['contact'])}"
    )


async def _fetch_by_filter(db: Database, filter_key: str) -> list[dict]:
    if filter_key.startswith("fmt_"):
        idx = int(filter_key.split("_", 1)[1])
        return await db.get_vacancies(only_active=True, work_format=WORK_FORMATS[idx])
    if filter_key.startswith("cat_"):
        idx = int(filter_key.split("_", 1)[1])
        return await db.get_vacancies(only_active=True, category=CATEGORIES[idx])
    return await db.get_vacancies(only_active=True)


# ---------- Browse & Filter Vacancies ----------


@router.message(F.text == "💼 Барлық бос орындар")
async def show_all_vacancies(message: Message, db: Database) -> None:
    vacancies = await db.get_vacancies(only_active=True)
    if not vacancies:
        await message.answer("Қазіргі уақытта белсенді бос орындар жоқ. Кейінірек қайта тексеріңіз 🙏")
        return

    v = vacancies[0]
    await message.answer(
        format_vacancy_card(v),
        reply_markup=vacancy_actions_kb(v["id"], 0, len(vacancies), "all"),
        parse_mode="HTML",
    )


@router.message(F.text == "🔍 Сүзгі бойынша іздеу")
async def show_filters(message: Message) -> None:
    await message.answer(
        "Өзіңізге ыңғайлы жұмыс форматын немесе саланы таңдаңыз:",
        reply_markup=filter_menu_kb(),
    )


@router.callback_query(F.data.startswith("flt_fmt:"))
async def filter_by_format(callback: CallbackQuery, db: Database) -> None:
    idx = int(callback.data.split(":")[1])
    filter_key = f"fmt_{idx}"
    vacancies = await _fetch_by_filter(db, filter_key)
    if not vacancies:
        await callback.answer("Бұл форматта бос орындар табылмады.", show_alert=True)
        return

    v = vacancies[0]
    await callback.message.edit_text(
        format_vacancy_card(v),
        reply_markup=vacancy_actions_kb(v["id"], 0, len(vacancies), filter_key),
        parse_mode="HTML",
    )
    await callback.answer()


@router.callback_query(F.data.startswith("flt_cat:"))
async def filter_by_category(callback: CallbackQuery, db: Database) -> None:
    idx = int(callback.data.split(":")[1])
    filter_key = f"cat_{idx}"
    vacancies = await _fetch_by_filter(db, filter_key)
    if not vacancies:
        await callback.answer("Бұл санатта бос орындар табылмады.", show_alert=True)
        return

    v = vacancies[0]
    await callback.message.edit_text(
        format_vacancy_card(v),
        reply_markup=vacancy_actions_kb(v["id"], 0, len(vacancies), filter_key),
        parse_mode="HTML",
    )
    await callback.answer()


@router.callback_query(F.data.startswith("vpage:"))
async def paginate_vacancies(callback: CallbackQuery, db: Database) -> None:
    _, filter_key, idx_str = callback.data.split(":")
    index = int(idx_str)
    vacancies = await _fetch_by_filter(db, filter_key)
    if not vacancies:
        await callback.answer("Бос орындар табылмады.", show_alert=True)
        return

    index = max(0, min(index, len(vacancies) - 1))
    v = vacancies[index]
    await callback.message.edit_text(
        format_vacancy_card(v),
        reply_markup=vacancy_actions_kb(v["id"], index, len(vacancies), filter_key),
        parse_mode="HTML",
    )
    await callback.answer()


# ---------- Resume Setup ----------


@router.message(F.text == "📝 Менің түйіндемем")
async def show_or_edit_resume(
    message: Message, state: FSMContext, db: Database
) -> None:
    user = await db.get_user(message.from_user.id)
    if user and user.get("phone"):
        text = (
            "<b>📄 Сіздің сақталған түйіндемеңіз:</b>\n\n"
            f"👤 Аты-жөні: {html.escape(user.get('full_name') or '-')}\n"
            f"📍 Қала: {html.escape(user.get('city') or '-')}\n"
            f"♿ Ерекшелік / Қолжетімділік талабы: {html.escape(user.get('disability_info') or '-')}\n"
            f"🛠 Дағдылар мен тәжірибе: {html.escape(user.get('skills') or '-')}\n"
            f"📞 Байланыс: {html.escape(user.get('phone') or '-')}\n\n"
            "Түйіндемені жаңартқыңыз келсе, аты-жөніңізді қайта жазып жіберіңіз (немесе ❌ Болдырмау басыңыз)."
        )
    else:
        text = (
            "<b>📝 Түйіндеме толтыру</b>\n\n"
            "Алдымен толық <b>аты-жөніңізді</b> жазыңыз:"
        )

    await state.set_state(ResumeSetup.full_name)
    await message.answer(text, reply_markup=cancel_kb(), parse_mode="HTML")


@router.message(ResumeSetup.full_name)
async def resume_full_name(message: Message, state: FSMContext) -> None:
    await state.update_data(full_name=message.text.strip())
    await state.set_state(ResumeSetup.city)
    await message.answer("📍 Қай қалада тұрасыз? (Мысалы: Алматы, Астана, Шымкент)")


@router.message(ResumeSetup.city)
async def resume_city(message: Message, state: FSMContext) -> None:
    await state.update_data(city=message.text.strip())
    await state.set_state(ResumeSetup.disability_info)
    await message.answer(
        "♿ Қандай жұмыс жағдайы сізге ыңғайлы?\n"
        "(Мысалы: «Тек қашықтан», «1-топ мүгедектігі, икемді кесте», «Пандус қажет» немесе «Ерекше талап жоқ»)"
    )


@router.message(ResumeSetup.disability_info)
async def resume_disability(message: Message, state: FSMContext) -> None:
    await state.update_data(disability_info=message.text.strip())
    await state.set_state(ResumeSetup.skills)
    await message.answer(
        "🛠 Қандай дағдыларыңыз немесе жұмыс тәжірибеңіз бар?\n"
        "(Мысалы: Excel, SMM, оператор, бағдарламалау, дизайн, мәтін теру)"
    )


@router.message(ResumeSetup.skills)
async def resume_skills(message: Message, state: FSMContext) -> None:
    await state.update_data(skills=message.text.strip())
    await state.set_state(ResumeSetup.phone)
    await message.answer("📞 Байланыс нөміріңізді немесе Telegram @username жазыңыз:")


@router.message(ResumeSetup.phone)
async def resume_phone(
    message: Message, state: FSMContext, db: Database, config: Config
) -> None:
    data = await state.get_data()
    await db.update_resume(
        telegram_id=message.from_user.id,
        full_name=data["full_name"],
        city=data["city"],
        disability_info=data["disability_info"],
        skills=data["skills"],
        phone=message.text.strip(),
    )
    await state.clear()
    is_admin = message.from_user.id in config.admin_ids
    await message.answer(
        "✅ Түйіндемеңіз сәтті сақталды! Енді кез келген бос орынға өтініш жібере аласыз.",
        reply_markup=main_menu_kb(is_admin, config.webapp_url),
    )


# ---------- Apply to Vacancy ----------


@router.callback_query(F.data.startswith("apply:"))
async def start_apply(
    callback: CallbackQuery, state: FSMContext, db: Database
) -> None:
    vacancy_id = int(callback.data.split(":")[1])
    vacancy = await db.get_vacancy(vacancy_id)
    if not vacancy or not vacancy["is_active"]:
        await callback.answer("Бұл бос орын жабылған немесе өшірілген.", show_alert=True)
        return

    if await db.has_applied(vacancy_id, callback.from_user.id):
        await callback.answer("Сіз бұл бос орынға өтініш жіберіп қойғансыз ✅", show_alert=True)
        return

    await state.set_state(ApplyVacancy.message)
    await state.update_data(vacancy_id=vacancy_id)
    await callback.message.answer(
        f"💼 <b>{html.escape(vacancy['title'])}</b> орнына өтініш жіберу.\n\n"
        "Жұмыс берушіге қысқаша хат жазыңыз (немесе «Дайын» деп жіберсеңіз, түйіндемеңіз автоматты түрде кетеді):",
        reply_markup=cancel_kb(),
        parse_mode="HTML",
    )
    await callback.answer()


@router.message(ApplyVacancy.message)
async def finish_apply(
    message: Message, state: FSMContext, db: Database, config: Config, bot: Bot
) -> None:
    data = await state.get_data()
    vacancy_id = data["vacancy_id"]
    vacancy = await db.get_vacancy(vacancy_id)
    if not vacancy:
        await state.clear()
        await message.answer("Вакансия табылмады.", reply_markup=main_menu_kb(message.from_user.id in config.admin_ids))
        return

    note = message.text.strip()
    app_id = await db.add_application(vacancy_id, message.from_user.id, note)
    user = await db.get_user(message.from_user.id)

    username_str = f"@{user['username']}" if user and user.get("username") else "жоқ"
    admin_text = (
        f"📩 <b>Жаңа өтініш! (#{app_id})</b>\n\n"
        f"💼 Вакансия: <b>{html.escape(vacancy['title'])}</b> ({html.escape(vacancy['company'])})\n"
        f"👤 Кандидат: {html.escape((user or {}).get('full_name') or message.from_user.full_name)}\n"
        f"🔗 Telegram: {html.escape(username_str)} (ID: <code>{message.from_user.id}</code>)\n"
        f"📍 Қала: {html.escape((user or {}).get('city') or 'көрсетілмеген')}\n"
        f"♿ Жағдай талабы: {html.escape((user or {}).get('disability_info') or 'көрсетілмеген')}\n"
        f"🛠 Дағдылар: {html.escape((user or {}).get('skills') or 'көрсетілмеген')}\n"
        f"📞 Байланыс: {html.escape((user or {}).get('phone') or 'көрсетілмеген')}\n\n"
        f"💬 <b>Қосымша хат:</b> {html.escape(note)}"
    )

    for admin_id in config.admin_ids:
        try:
            await bot.send_message(
                admin_id,
                admin_text,
                reply_markup=admin_reply_kb(
                    user_id=message.from_user.id,
                    vacancy_id=vacancy_id,
                    app_id=app_id,
                ),
                parse_mode="HTML",
            )
        except Exception:
            pass

    await state.clear()
    is_admin = message.from_user.id in config.admin_ids
    await message.answer(
        "✅ Өтінішіңіз сәтті жіберілді! Әкімші қараған соң осында хабарлама келеді.",
        reply_markup=main_menu_kb(is_admin, config.webapp_url),
    )


# ---------- Ask Question about Vacancy ----------


@router.callback_query(F.data.startswith("ask:"))
async def start_ask(
    callback: CallbackQuery, state: FSMContext, db: Database
) -> None:
    vacancy_id = int(callback.data.split(":")[1])
    vacancy = await db.get_vacancy(vacancy_id)
    if not vacancy:
        await callback.answer("Вакансия табылмады.", show_alert=True)
        return

    await state.set_state(AskQuestion.question)
    await state.update_data(vacancy_id=vacancy_id)
    await callback.message.answer(
        f"💬 <b>{html.escape(vacancy['title'])}</b> бойынша сұрағыңызды жазыңыз.\n"
        "Сұрағыңыз тікелей әкімшіге жіберіледі және жауап осы чатқа келеді:",
        reply_markup=cancel_kb(),
        parse_mode="HTML",
    )
    await callback.answer()


@router.message(AskQuestion.question)
async def finish_ask(
    message: Message, state: FSMContext, db: Database, config: Config, bot: Bot
) -> None:
    data = await state.get_data()
    vacancy_id = data["vacancy_id"]
    vacancy = await db.get_vacancy(vacancy_id)
    question = message.text.strip()

    inquiry_id = await db.add_inquiry(vacancy_id, message.from_user.id, question)
    username_str = f"@{message.from_user.username}" if message.from_user.username else "жоқ"
    title = vacancy["title"] if vacancy else f"ID {vacancy_id}"

    admin_text = (
        f"❓ <b>Вакансия бойынша жаңа сұрақ! (#{inquiry_id})</b>\n\n"
        f"💼 Вакансия: <b>{html.escape(title)}</b>\n"
        f"👤 Қолданушы: {html.escape(message.from_user.full_name)} ({html.escape(username_str)})\n"
        f"🆔 ID: <code>{message.from_user.id}</code>\n\n"
        f"💬 <b>Сұрақ:</b>\n{html.escape(question)}"
    )

    for admin_id in config.admin_ids:
        try:
            await bot.send_message(
                admin_id,
                admin_text,
                reply_markup=admin_reply_kb(
                    user_id=message.from_user.id,
                    vacancy_id=vacancy_id,
                    inquiry_id=inquiry_id,
                ),
                parse_mode="HTML",
            )
        except Exception:
            pass

    await state.clear()
    is_admin = message.from_user.id in config.admin_ids
    await message.answer(
        "✅ Сұрағыңыз жіберілді! Жауап келген кезде сізге хабарлама келеді.",
        reply_markup=main_menu_kb(is_admin, config.webapp_url),
    )


# ---------- My Applications ----------


@router.message(F.text == "📩 Менің өтініштерім")
async def my_applications(message: Message, db: Database) -> None:
    apps = await db.get_user_applications(message.from_user.id)
    if not apps:
        await message.answer("Сіз әлі бірде-бір бос орынға өтініш жібермедіңіз.")
        return

    lines = ["<b>📩 Сіздің жіберген өтініштеріңіз:</b>\n"]
    for a in apps[:15]:
        status_label = STATUS_LABELS.get(a["status"], a["status"])
        lines.append(
            f"• <b>{html.escape(a['vacancy_title'])}</b> ({html.escape(a['company'])})\n"
            f"  Статус: {status_label}"
        )

    await message.answer("\n".join(lines), parse_mode="HTML")
