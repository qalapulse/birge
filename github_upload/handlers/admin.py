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
    admin_menu_kb,
    admin_reply_kb,
    admin_vacancy_manage_kb,
    cancel_kb,
    category_choice_kb,
    format_choice_kb,
    main_menu_kb,
    user_reply_vacancy_kb,
)
from states import AddVacancy, AdminReply

router = Router()


def _is_admin(user_id: int | None, config: Config) -> bool:
    return bool(user_id and user_id in config.admin_ids)


@router.message(F.text == "🛠 Админ панелі")
async def open_admin_panel(message: Message, config: Config) -> None:
    if not _is_admin(message.from_user.id, config):
        return
    await message.answer(
        "🛠 <b>Әкімші панеліне қош келдіңіз!</b>\nҚажетті әрекетті таңдаңыз:",
        reply_markup=admin_menu_kb(),
        parse_mode="HTML",
    )


@router.message(F.text == "🔙 Басты мәзір")
async def back_to_main(message: Message, state: FSMContext, config: Config) -> None:
    await state.clear()
    await message.answer(
        "Басты мәзірге оралдыңыз.",
        reply_markup=main_menu_kb(
            _is_admin(message.from_user.id, config), config.webapp_url
        ),
    )


# ---------- Add Vacancy Wizard ----------


@router.message(F.text == "➕ Жұмыс қосу")
async def add_vacancy_start(
    message: Message, state: FSMContext, config: Config
) -> None:
    if not _is_admin(message.from_user.id, config):
        return
    await state.set_state(AddVacancy.title)
    await message.answer(
        "1/9. Жұмыс орнының атауын жазыңыз (мысалы: <i>Қолдау қызметі операторы</i>):",
        reply_markup=cancel_kb(),
        parse_mode="HTML",
    )


@router.message(AddVacancy.title)
async def add_vacancy_title(message: Message, state: FSMContext) -> None:
    await state.update_data(title=message.text.strip())
    await state.set_state(AddVacancy.company)
    await message.answer("2/9. Компания немесе жұмыс беруші атауын жазыңыз:")


@router.message(AddVacancy.company)
async def add_vacancy_company(message: Message, state: FSMContext) -> None:
    await state.update_data(company=message.text.strip())
    await state.set_state(AddVacancy.category)
    await message.answer("3/9. Санатты таңдаңыз:", reply_markup=category_choice_kb())


@router.callback_query(AddVacancy.category, F.data.startswith("add_cat:"))
async def add_vacancy_category(callback: CallbackQuery, state: FSMContext) -> None:
    idx = int(callback.data.split(":")[1])
    await state.update_data(category=CATEGORIES[idx])
    await state.set_state(AddVacancy.work_format)
    await callback.message.answer(
        "4/9. Жұмыс форматын таңдаңыз:",
        reply_markup=format_choice_kb(),
    )
    await callback.answer()


@router.callback_query(AddVacancy.work_format, F.data.startswith("add_fmt:"))
async def add_vacancy_format(callback: CallbackQuery, state: FSMContext) -> None:
    idx = int(callback.data.split(":")[1])
    await state.update_data(work_format=WORK_FORMATS[idx])
    await state.set_state(AddVacancy.city)
    await callback.message.answer(
        "5/9. Қаланы жазыңыз (немесе «Бүкіл Қазақстан / Қашықтан»):"
    )
    await callback.answer()


@router.message(AddVacancy.city)
async def add_vacancy_city(message: Message, state: FSMContext) -> None:
    await state.update_data(city=message.text.strip())
    await state.set_state(AddVacancy.salary)
    await message.answer(
        "6/9. Жалақы мөлшерін жазыңыз (мысалы: <i>200 000 - 300 000 ₸</i> немесе <i>Келісім бойынша</i>):",
        parse_mode="HTML",
    )


@router.message(AddVacancy.salary)
async def add_vacancy_salary(message: Message, state: FSMContext) -> None:
    await state.update_data(salary=message.text.strip())
    await state.set_state(AddVacancy.accessibility)
    await message.answer(
        "7/9. Мүмкіндігі шектеулі жандарға қандай жағдайлар жасалған?\n"
        "(Мысалы: <i>Толық қашықтан, икемді график, скринридерге бейімделген, пандус бар</i>):",
        parse_mode="HTML",
    )


@router.message(AddVacancy.accessibility)
async def add_vacancy_accessibility(message: Message, state: FSMContext) -> None:
    await state.update_data(accessibility=message.text.strip())
    await state.set_state(AddVacancy.description)
    await message.answer("8/9. Міндеттер мен талаптарды (сипаттаманы) жазыңыз:")


@router.message(AddVacancy.description)
async def add_vacancy_description(message: Message, state: FSMContext) -> None:
    await state.update_data(description=message.text.strip())
    await state.set_state(AddVacancy.contact)
    await message.answer("9/9. Байланыс деректерін жазыңыз (телефон, WhatsApp немесе @username):")


@router.message(AddVacancy.contact)
async def add_vacancy_contact(
    message: Message, state: FSMContext, db: Database
) -> None:
    await state.update_data(contact=message.text.strip())
    data = await state.get_data()
    vacancy_id = await db.add_vacancy(data, message.from_user.id)
    await state.clear()

    await message.answer(
        f"✅ Бос орын сәтті қосылды! (ID: #{vacancy_id})\n"
        "Енді барлық қолданушылар оны «💼 Барлық бос орындар» бөлімінен көре алады.",
        reply_markup=admin_menu_kb(),
    )


# ---------- Manage Vacancies ----------


@router.message(F.text == "📋 Жұмыстарды басқару")
async def manage_vacancies(
    message: Message, db: Database, config: Config
) -> None:
    if not _is_admin(message.from_user.id, config):
        return
    vacancies = await db.get_vacancies(only_active=False)
    if not vacancies:
        await message.answer("Әзірге бірде-бір вакансия жоқ.")
        return

    for v in vacancies[:15]:
        status = "🟢 Белсенді" if v["is_active"] else "🔴 Жабық"
        text = (
            f"<b>#{v['id']} — {html.escape(v['title'])}</b>\n"
            f"🏢 {html.escape(v['company'])} | {status}\n"
            f"💰 {html.escape(v['salary'])}"
        )
        await message.answer(
            text,
            reply_markup=admin_vacancy_manage_kb(v["id"], v["is_active"]),
            parse_mode="HTML",
        )


@router.callback_query(F.data.startswith("adm_toggle:"))
async def toggle_vacancy(
    callback: CallbackQuery, db: Database, config: Config
) -> None:
    if not _is_admin(callback.from_user.id, config):
        await callback.answer("Рұқсат жоқ.", show_alert=True)
        return
    vacancy_id = int(callback.data.split(":")[1])
    new_status = await db.toggle_vacancy_status(vacancy_id)
    if new_status is None:
        await callback.answer("Вакансия табылмады.", show_alert=True)
        return

    v = await db.get_vacancy(vacancy_id)
    status_label = "🟢 Белсенді" if new_status else "🔴 Жабық"
    await callback.message.edit_text(
        f"<b>#{v['id']} — {html.escape(v['title'])}</b>\n"
        f"🏢 {html.escape(v['company'])} | {status_label}\n"
        f"💰 {html.escape(v['salary'])}",
        reply_markup=admin_vacancy_manage_kb(v["id"], new_status),
        parse_mode="HTML",
    )
    await callback.answer("Статус жаңартылды ✅")


@router.callback_query(F.data.startswith("adm_del:"))
async def delete_vacancy(
    callback: CallbackQuery, db: Database, config: Config
) -> None:
    if not _is_admin(callback.from_user.id, config):
        await callback.answer("Рұқсат жоқ.", show_alert=True)
        return
    vacancy_id = int(callback.data.split(":")[1])
    await db.delete_vacancy(vacancy_id)
    await callback.message.edit_text(f"🗑 Вакансия #{vacancy_id} өшірілді.")
    await callback.answer("Өшірілді")


# ---------- Applications & Reply ----------


@router.message(F.text == "📬 Келген өтініштер")
async def view_applications(
    message: Message, db: Database, config: Config
) -> None:
    if not _is_admin(message.from_user.id, config):
        return
    apps = await db.get_recent_applications(limit=10)
    if not apps:
        await message.answer("Әзірге өтініштер түскен жоқ.")
        return

    for a in apps:
        username = f"@{a['username']}" if a.get("username") else "жоқ"
        status_label = STATUS_LABELS.get(a["status"], a["status"])
        text = (
            f"📩 <b>Өтініш #{a['id']}</b>\n"
            f"💼 Вакансия: <b>{html.escape(a['vacancy_title'])}</b> ({html.escape(a['company'])})\n"
            f"👤 Кандидат: {html.escape(a.get('full_name') or 'Аты жоқ')} ({html.escape(username)})\n"
            f"📞 Байланыс: {html.escape(a.get('phone') or '-')}\n"
            f"💬 Хат: {html.escape(a.get('message') or '-')}\n"
            f"📌 Статус: {status_label}"
        )
        await message.answer(
            text,
            reply_markup=admin_reply_kb(
                user_id=a["user_id"],
                vacancy_id=a["vacancy_id"],
                app_id=a["id"],
            ),
            parse_mode="HTML",
        )


@router.message(F.text == "❓ Келген сұрақтар")
async def view_inquiries(
    message: Message, db: Database, config: Config
) -> None:
    if not _is_admin(message.from_user.id, config):
        return
    inquiries = await db.get_recent_inquiries(limit=10)
    if not inquiries:
        await message.answer("Әзірге сұрақтар түскен жоқ.")
        return

    for inq in inquiries:
        username = f"@{inq['username']}" if inq.get("username") else "жоқ"
        ans = inq.get("answer")
        status = f"✅ Жауап берілген:\n<i>{html.escape(ans)}</i>" if ans else "⏳ Жауап күтілуде"
        text = (
            f"❓ <b>Сұрақ #{inq['id']}</b>\n"
            f"💼 Вакансия: <b>{html.escape(inq['vacancy_title'])}</b> ({html.escape(inq['company'])})\n"
            f"👤 Қолданушы: {html.escape(inq.get('full_name') or 'Аты жоқ')} ({html.escape(username)})\n\n"
            f"💬 <b>Сұрақ:</b> {html.escape(inq['question'])}\n\n"
            f"{status}"
        )
        await message.answer(
            text,
            reply_markup=admin_reply_kb(
                user_id=inq["user_id"],
                vacancy_id=inq["vacancy_id"],
                inquiry_id=inq["id"],
            ),
            parse_mode="HTML",
        )


@router.callback_query(F.data.startswith("app_status:"))
async def change_app_status(
    callback: CallbackQuery, db: Database, config: Config, bot: Bot
) -> None:
    if not _is_admin(callback.from_user.id, config):
        await callback.answer("Рұқсат жоқ.", show_alert=True)
        return

    _, app_id_s, new_status, user_id_s, vacancy_id_s = callback.data.split(":")
    app_id = int(app_id_s)
    user_id = int(user_id_s)
    vacancy_id = int(vacancy_id_s)

    await db.update_application_status(app_id, new_status)
    vacancy = await db.get_vacancy(vacancy_id)
    title = vacancy["title"] if vacancy else f"#{vacancy_id}"
    status_label = STATUS_LABELS.get(new_status, new_status)

    try:
        await bot.send_message(
            user_id,
            f"🔔 <b>Өтініш статусы жаңартылды!</b>\n\n"
            f"💼 Вакансия: <b>{html.escape(title)}</b>\n"
            f"📌 Жаңа статус: {status_label}",
            parse_mode="HTML",
        )
    except Exception:
        pass

    await callback.answer(f"Статус өзгертілді: {status_label}", show_alert=True)


@router.callback_query(F.data.startswith("adm_reply:"))
async def start_admin_reply(
    callback: CallbackQuery, state: FSMContext, config: Config
) -> None:
    if not _is_admin(callback.from_user.id, config):
        await callback.answer("Рұқсат жоқ.", show_alert=True)
        return

    _, user_id_s, vacancy_id_s, inquiry_id_s = callback.data.split(":")
    await state.set_state(AdminReply.text)
    await state.update_data(
        target_user_id=int(user_id_s),
        vacancy_id=int(vacancy_id_s),
        inquiry_id=int(inquiry_id_s),
    )
    await callback.message.answer(
        "✉️ Кандидатқа жіберілетін жауап мәтінін жазыңыз:",
        reply_markup=cancel_kb(),
    )
    await callback.answer()


@router.message(AdminReply.text)
async def finish_admin_reply(
    message: Message, state: FSMContext, db: Database, bot: Bot
) -> None:
    data = await state.get_data()
    target_user_id = data["target_user_id"]
    vacancy_id = data["vacancy_id"]
    inquiry_id = data["inquiry_id"]

    vacancy = await db.get_vacancy(vacancy_id)
    title = vacancy["title"] if vacancy else f"#{vacancy_id}"
    reply_text = message.text.strip()

    if inquiry_id:
        await db.set_inquiry_answer(inquiry_id, reply_text)

    try:
        await bot.send_message(
            target_user_id,
            f"✉️ <b>Әкімшіден жауап келді!</b>\n"
            f"💼 Вакансия: <b>{html.escape(title)}</b>\n\n"
            f"💬 {html.escape(reply_text)}",
            reply_markup=user_reply_vacancy_kb(vacancy_id),
            parse_mode="HTML",
        )
        await message.answer("✅ Жауап кандидатқа жіберілді!", reply_markup=admin_menu_kb())
    except Exception as exc:
        await message.answer(
            f"❌ Хабарлама жіберу мүмкін болмады: {exc}",
            reply_markup=admin_menu_kb(),
        )

    await state.clear()


# ---------- Statistics ----------


@router.message(F.text == "📊 Статистика")
async def show_stats(message: Message, db: Database, config: Config) -> None:
    if not _is_admin(message.from_user.id, config):
        return
    s = await db.get_stats()
    text = (
        "<b>📊 Бот статистикасы:</b>\n\n"
        f"👥 Тіркелген қолданушылар: <b>{s['users']}</b>\n"
        f"🟢 Белсенді вакансиялар: <b>{s['active_vacancies']}</b>\n"
        f"📁 Барлық вакансиялар: <b>{s['total_vacancies']}</b>\n"
        f"📩 Жіберілген өтініштер: <b>{s['applications']}</b>\n"
        f"❓ Қойылған сұрақтар: <b>{s['inquiries']}</b>"
    )
    await message.answer(text, parse_mode="HTML")
