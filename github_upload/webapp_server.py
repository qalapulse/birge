import html
import os
from aiohttp import web
from aiogram import Bot

from config import Config
from database import Database
from keyboards import admin_reply_kb


def create_webapp(db: Database, bot: Bot, config: Config) -> web.Application:
    app = web.Application()
    webapp_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "webapp")

    async def index_handler(_request: web.Request) -> web.FileResponse:
        return web.FileResponse(os.path.join(webapp_dir, "index.html"))

    async def health_handler(_request: web.Request) -> web.Response:
        return web.json_response({"status": "ok"})

    async def get_vacancies(request: web.Request) -> web.Response:
        work_format = request.query.get("format") or None
        category = request.query.get("category") or None
        search = (request.query.get("q") or "").strip().lower()

        vacancies = await db.get_vacancies(
            only_active=True,
            work_format=work_format,
            category=category,
        )
        if search:
            vacancies = [
                v
                for v in vacancies
                if search in v["title"].lower()
                or search in v["company"].lower()
                or search in v["city"].lower()
                or search in v["accessibility"].lower()
                or search in v["description"].lower()
            ]
        return web.json_response({"vacancies": vacancies})

    async def post_apply(request: web.Request) -> web.Response:
        try:
            payload = await request.json()
        except Exception:
            return web.json_response({"ok": False, "error": "Invalid JSON"}, status=400)

        vacancy_id = int(payload.get("vacancy_id", 0))
        user_id = int(payload.get("user_id", 0))
        user_name = str(payload.get("user_name", "") or "Қолданушы").strip()
        username = str(payload.get("username", "") or "").strip() or None
        phone = str(payload.get("phone", "") or "").strip()
        note = str(payload.get("message", "") or "Mini App арқылы өтініш").strip()

        if not vacancy_id or not user_id:
            return web.json_response(
                {"ok": False, "error": "Telegram арқылы кіру қажет"}, status=400
            )

        vacancy = await db.get_vacancy(vacancy_id)
        if not vacancy or not vacancy["is_active"]:
            return web.json_response(
                {"ok": False, "error": "Вакансия табылмады немесе жабық"}, status=404
            )

        if await db.has_applied(vacancy_id, user_id):
            return web.json_response(
                {"ok": False, "error": "Сіз бұл орынға өтініш жіберіп қойғансыз"},
                status=409,
            )

        await db.upsert_user(user_id, username, user_name)
        app_id = await db.add_application(vacancy_id, user_id, note)
        user = await db.get_user(user_id)

        username_str = f"@{username}" if username else "жоқ"
        contact_info = phone or (user or {}).get("phone") or "көрсетілмеген"

        admin_text = (
            f"📩 <b>Жаңа өтініш (Mini App)! (#{app_id})</b>\n\n"
            f"💼 Вакансия: <b>{html.escape(vacancy['title'])}</b> ({html.escape(vacancy['company'])})\n"
            f"👤 Кандидат: {html.escape(user_name)}\n"
            f"🔗 Telegram: {html.escape(username_str)} (ID: <code>{user_id}</code>)\n"
            f"📞 Байланыс: {html.escape(contact_info)}\n\n"
            f"💬 <b>Хат:</b> {html.escape(note)}"
        )

        for admin_id in config.admin_ids:
            try:
                await bot.send_message(
                    admin_id,
                    admin_text,
                    reply_markup=admin_reply_kb(
                        user_id=user_id,
                        vacancy_id=vacancy_id,
                        app_id=app_id,
                    ),
                    parse_mode="HTML",
                )
            except Exception:
                pass

        return web.json_response({"ok": True, "application_id": app_id})

    async def post_ask(request: web.Request) -> web.Response:
        try:
            payload = await request.json()
        except Exception:
            return web.json_response({"ok": False, "error": "Invalid JSON"}, status=400)

        vacancy_id = int(payload.get("vacancy_id", 0))
        user_id = int(payload.get("user_id", 0))
        user_name = str(payload.get("user_name", "") or "Қолданушы").strip()
        username = str(payload.get("username", "") or "").strip() or None
        question = str(payload.get("question", "") or "").strip()

        if not vacancy_id or not user_id or not question:
            return web.json_response(
                {"ok": False, "error": "Сұрақ мәтінін жазыңыз"}, status=400
            )

        vacancy = await db.get_vacancy(vacancy_id)
        if not vacancy:
            return web.json_response(
                {"ok": False, "error": "Вакансия табылмады"}, status=404
            )

        await db.upsert_user(user_id, username, user_name)
        inquiry_id = await db.add_inquiry(vacancy_id, user_id, question)
        username_str = f"@{username}" if username else "жоқ"

        admin_text = (
            f"❓ <b>Жаңа сұрақ (Mini App)! (#{inquiry_id})</b>\n\n"
            f"💼 Вакансия: <b>{html.escape(vacancy['title'])}</b>\n"
            f"👤 Қолданушы: {html.escape(user_name)} ({html.escape(username_str)})\n"
            f"🆔 ID: <code>{user_id}</code>\n\n"
            f"💬 <b>Сұрақ:</b>\n{html.escape(question)}"
        )

        for admin_id in config.admin_ids:
            try:
                await bot.send_message(
                    admin_id,
                    admin_text,
                    reply_markup=admin_reply_kb(
                        user_id=user_id,
                        vacancy_id=vacancy_id,
                        inquiry_id=inquiry_id,
                    ),
                    parse_mode="HTML",
                )
            except Exception:
                pass

        return web.json_response({"ok": True, "inquiry_id": inquiry_id})

    app.router.add_get("/", index_handler)
    app.router.add_get("/health", health_handler)
    app.router.add_get("/api/vacancies", get_vacancies)
    app.router.add_post("/api/apply", post_apply)
    app.router.add_post("/api/ask", post_ask)
    app.router.add_static("/static", webapp_dir)

    return app
