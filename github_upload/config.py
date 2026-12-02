import os
from dataclasses import dataclass
from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class Config:
    bot_token: str
    admin_ids: tuple[int, ...]
    db_path: str
    database_url: str
    webapp_url: str
    webapp_port: int


def load_config() -> Config:
    bot_token = os.getenv("BOT_TOKEN", "").strip()
    if not bot_token or bot_token == "your_telegram_bot_token_here":
        raise ValueError(
            "BOT_TOKEN орнатылмаған! .env файлын жасап, @BotFather берген токенді жазыңыз."
        )

    raw_admins = os.getenv("ADMIN_IDS", "")
    admin_ids = tuple(
        int(x.strip())
        for x in raw_admins.split(",")
        if x.strip().isdigit()
    )

    database_url = os.getenv("DATABASE_URL", "").strip()
    webapp_url = os.getenv("WEBAPP_URL", "").strip()
    port_raw = (os.getenv("PORT") or os.getenv("WEBAPP_PORT") or "8080").strip()
    webapp_port = int(port_raw) if port_raw.isdigit() else 8080

    base_dir = os.path.dirname(os.path.abspath(__file__))
    db_path = os.path.join(base_dir, "jobs_bot.db")

    return Config(
        bot_token=bot_token,
        admin_ids=admin_ids,
        db_path=db_path,
        database_url=database_url,
        webapp_url=webapp_url,
        webapp_port=webapp_port,
    )
