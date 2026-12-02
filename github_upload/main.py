import asyncio
import logging

from aiohttp import web
from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage

from config import load_config
from database import Database
from handlers import get_main_router
from webapp_server import create_webapp


async def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    )

    config = load_config()
    db = Database(config.db_path, database_url=config.database_url)
    await db.init()

    bot = Bot(token=config.bot_token)
    dp = Dispatcher(storage=MemoryStorage())
    dp.include_router(get_main_router())

    webapp = create_webapp(db=db, bot=bot, config=config)
    runner = web.AppRunner(webapp)
    await runner.setup()
    site = web.TCPSite(runner, host="0.0.0.0", port=config.webapp_port)
    await site.start()

    logging.info("Mini App сервері іске қосылды: http://localhost:%s", config.webapp_port)
    logging.info("Бот іске қосылды...")
    try:
        await dp.start_polling(bot, db=db, config=config)
    finally:
        await runner.cleanup()
        await db.close()


if __name__ == "__main__":
    asyncio.run(main())
