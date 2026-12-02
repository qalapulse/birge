import html
from aiogram import F, Router
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from config import Config
from database import Database
from keyboards import main_menu_kb

router = Router()


@router.message(CommandStart())
async def cmd_start(
    message: Message, state: FSMContext, db: Database, config: Config
) -> None:
    await state.clear()
    user = message.from_user
    if user:
        await db.upsert_user(user.id, user.username, user.full_name)

    is_admin = bool(user and user.id in config.admin_ids)
    name = html.escape(user.first_name) if user and user.first_name else "Қолданушы"

    text = (
        f"Сәлеметсіз бе, <b>{name}</b>! 👋\n\n"
        "Бұл — <b>Birge</b> (мүмкіндігі шектеулі жандарға арналған инклюзивті жұмыс іздеу боты).\n\n"
        "Мұнда сіз:\n"
        "• 💼 Ыңғайлы (қашықтан, икемді, бейімделген) бос орындарды көре аласыз\n"
        "• 📝 Түйіндемеңізді толтырып, бір батырмамен өтініш жібере аласыз\n"
        "• 💬 Жұмыс берушіге/әкімшіге тікелей сұрақ қойып, жауап ала аласыз\n\n"
        "Төмендегі мәзірден қажетті бөлімді таңдаңыз 👇"
    )
    await message.answer(
        text,
        reply_markup=main_menu_kb(is_admin, config.webapp_url),
        parse_mode="HTML",
    )


@router.message(F.text == "📱 Қосымшаға өту")
async def open_webapp_fallback(message: Message, config: Config) -> None:
    if config.webapp_url.startswith("https://"):
        await message.answer(
            "Қосымшаны ашу үшін төмендегі батырманы басыңыз:",
            reply_markup=main_menu_kb(
                bool(message.from_user and message.from_user.id in config.admin_ids),
                config.webapp_url,
            ),
        )
        return

    await message.answer(
        "📱 <b>Қосымша (Mini App) локальді түрде қосулы!</b>\n\n"
        f"🌐 Браузерден ашу: <code>http://localhost:{config.webapp_port}</code>\n\n"
        "<i>Telegram ішінде тікелей ашылуы үшін HTTPS сілтеме қажет. "
        "Ол үшін бөлек терминалда Cloudflare Tunnel немесе ngrok іске қосып, "
        "алған HTTPS сілтемені .env файлындағы WEBAPP_URL жолына жазыңыз.</i>",
        parse_mode="HTML",
    )


@router.message(Command("myid"))
async def cmd_myid(message: Message) -> None:
    uid = message.from_user.id if message.from_user else 0
    await message.answer(
        f"Сіздің Telegram ID нөміріңіз: <code>{uid}</code>",
        parse_mode="HTML",
    )


@router.message(Command("help"))
@router.message(F.text == "ℹ️ Анықтама / Көмек")
async def cmd_help(message: Message, config: Config) -> None:
    is_admin = bool(message.from_user and message.from_user.id in config.admin_ids)
    text = (
        "<b>ℹ️ Ботты қолдану нұсқаулығы:</b>\n\n"
        "1️⃣ <b>💼 Барлық бос орындар</b> — белсенді жұмыстар тізімін көру.\n"
        "2️⃣ <b>🔍 Сүзгі бойынша іздеу</b> — жұмыс форматы (қашықтан, гибрид, кеңсе) немесе сала бойынша іздеу.\n"
        "3️⃣ <b>📝 Менің түйіндемем</b> — аты-жөніңіз, қалаңыз, дағдыларыңыз бен байланыс нөміріңізді сақтау.\n"
        "4️⃣ <b>✅ Өтініш жіберу / 💬 Сұрақ қою</b> — әр вакансияның астындағы батырмалар арқылы жұмысқа өтініш қалдыруға немесе сұрақ қоюға болады.\n\n"
        "<i>Көмек немесе техникалық сұрақтар үшін: /myid арқылы ID-іңізді біле аласыз.</i>"
    )
    await message.answer(
        text,
        reply_markup=main_menu_kb(is_admin, config.webapp_url),
        parse_mode="HTML",
    )


@router.message(Command("cancel"))
@router.message(F.text == "❌ Болдырмау")
async def cmd_cancel(message: Message, state: FSMContext, config: Config) -> None:
    await state.clear()
    is_admin = bool(message.from_user and message.from_user.id in config.admin_ids)
    await message.answer(
        "Әрекет тоқтатылды. Басты мәзірге оралдыңыз.",
        reply_markup=main_menu_kb(is_admin, config.webapp_url),
    )


@router.callback_query(F.data == "noop")
async def cb_noop(callback: CallbackQuery) -> None:
    await callback.answer()
