import aiosqlite
import asyncpg
from typing import Any


class Database:
    def __init__(self, db_path: str, database_url: str = "") -> None:
        self.db_path = db_path
        self.database_url = database_url.strip()
        self.is_pg = bool(self.database_url)
        self._pg_pool: asyncpg.Pool | None = None

    async def init(self) -> None:
        if self.is_pg:
            self._pg_pool = await asyncpg.create_pool(self.database_url, min_size=1, max_size=5)
            async with self._pg_pool.acquire() as conn:
                await conn.execute(
                    """
                    CREATE TABLE IF NOT EXISTS users (
                        telegram_id BIGINT PRIMARY KEY,
                        username TEXT,
                        full_name TEXT,
                        city TEXT,
                        disability_info TEXT,
                        skills TEXT,
                        phone TEXT,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    );

                    CREATE TABLE IF NOT EXISTS vacancies (
                        id SERIAL PRIMARY KEY,
                        title TEXT NOT NULL,
                        company TEXT NOT NULL,
                        category TEXT NOT NULL,
                        work_format TEXT NOT NULL,
                        city TEXT NOT NULL,
                        salary TEXT NOT NULL,
                        accessibility TEXT NOT NULL,
                        description TEXT NOT NULL,
                        contact TEXT NOT NULL,
                        is_active INTEGER DEFAULT 1,
                        created_by BIGINT,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    );

                    CREATE TABLE IF NOT EXISTS applications (
                        id SERIAL PRIMARY KEY,
                        vacancy_id INTEGER NOT NULL REFERENCES vacancies(id) ON DELETE CASCADE,
                        user_id BIGINT NOT NULL REFERENCES users(telegram_id),
                        message TEXT,
                        status TEXT DEFAULT 'new',
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    );

                    CREATE TABLE IF NOT EXISTS inquiries (
                        id SERIAL PRIMARY KEY,
                        vacancy_id INTEGER NOT NULL REFERENCES vacancies(id) ON DELETE CASCADE,
                        user_id BIGINT NOT NULL REFERENCES users(telegram_id),
                        question TEXT NOT NULL,
                        answer TEXT,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    );
                    """
                )
            return

        async with aiosqlite.connect(self.db_path) as db:
            await db.executescript(
                """
                CREATE TABLE IF NOT EXISTS users (
                    telegram_id INTEGER PRIMARY KEY,
                    username TEXT,
                    full_name TEXT,
                    city TEXT,
                    disability_info TEXT,
                    skills TEXT,
                    phone TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );

                CREATE TABLE IF NOT EXISTS vacancies (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    company TEXT NOT NULL,
                    category TEXT NOT NULL,
                    work_format TEXT NOT NULL,
                    city TEXT NOT NULL,
                    salary TEXT NOT NULL,
                    accessibility TEXT NOT NULL,
                    description TEXT NOT NULL,
                    contact TEXT NOT NULL,
                    is_active INTEGER DEFAULT 1,
                    created_by INTEGER,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );

                CREATE TABLE IF NOT EXISTS applications (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    vacancy_id INTEGER NOT NULL,
                    user_id INTEGER NOT NULL,
                    message TEXT,
                    status TEXT DEFAULT 'new',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (vacancy_id) REFERENCES vacancies (id) ON DELETE CASCADE,
                    FOREIGN KEY (user_id) REFERENCES users (telegram_id)
                );

                CREATE TABLE IF NOT EXISTS inquiries (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    vacancy_id INTEGER NOT NULL,
                    user_id INTEGER NOT NULL,
                    question TEXT NOT NULL,
                    answer TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (vacancy_id) REFERENCES vacancies (id) ON DELETE CASCADE,
                    FOREIGN KEY (user_id) REFERENCES users (telegram_id)
                );
                """
            )
            await db.commit()

    async def close(self) -> None:
        if self._pg_pool:
            await self._pg_pool.close()

    # ---------- Users / Resume ----------

    async def upsert_user(
        self, telegram_id: int, username: str | None, full_name: str | None
    ) -> None:
        if self.is_pg:
            async with self._pg_pool.acquire() as conn:
                await conn.execute(
                    """
                    INSERT INTO users (telegram_id, username, full_name)
                    VALUES ($1, $2, $3)
                    ON CONFLICT(telegram_id) DO UPDATE SET
                        username = COALESCE(EXCLUDED.username, users.username)
                    """,
                    telegram_id,
                    username,
                    full_name,
                )
            return

        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                """
                INSERT INTO users (telegram_id, username, full_name)
                VALUES (?, ?, ?)
                ON CONFLICT(telegram_id) DO UPDATE SET
                    username = COALESCE(excluded.username, users.username)
                """,
                (telegram_id, username, full_name),
            )
            await db.commit()

    async def update_resume(
        self,
        telegram_id: int,
        full_name: str,
        city: str,
        disability_info: str,
        skills: str,
        phone: str,
    ) -> None:
        if self.is_pg:
            async with self._pg_pool.acquire() as conn:
                await conn.execute(
                    """
                    UPDATE users
                    SET full_name = $1, city = $2, disability_info = $3, skills = $4, phone = $5
                    WHERE telegram_id = $6
                    """,
                    full_name,
                    city,
                    disability_info,
                    skills,
                    phone,
                    telegram_id,
                )
            return

        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                """
                UPDATE users
                SET full_name = ?, city = ?, disability_info = ?, skills = ?, phone = ?
                WHERE telegram_id = ?
                """,
                (full_name, city, disability_info, skills, phone, telegram_id),
            )
            await db.commit()

    async def get_user(self, telegram_id: int) -> dict[str, Any] | None:
        if self.is_pg:
            async with self._pg_pool.acquire() as conn:
                row = await conn.fetchrow(
                    "SELECT * FROM users WHERE telegram_id = $1", telegram_id
                )
                return dict(row) if row else None

        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute(
                "SELECT * FROM users WHERE telegram_id = ?", (telegram_id,)
            ) as cursor:
                row = await cursor.fetchone()
                return dict(row) if row else None

    # ---------- Vacancies ----------

    async def add_vacancy(self, data: dict[str, Any], created_by: int) -> int:
        vals = (
            data["title"],
            data["company"],
            data["category"],
            data["work_format"],
            data["city"],
            data["salary"],
            data["accessibility"],
            data["description"],
            data["contact"],
            created_by,
        )
        if self.is_pg:
            async with self._pg_pool.acquire() as conn:
                row = await conn.fetchrow(
                    """
                    INSERT INTO vacancies (
                        title, company, category, work_format, city,
                        salary, accessibility, description, contact, created_by
                    )
                    VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10)
                    RETURNING id
                    """,
                    *vals,
                )
                return int(row["id"]) if row else 0

        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute(
                """
                INSERT INTO vacancies (
                    title, company, category, work_format, city,
                    salary, accessibility, description, contact, created_by
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                vals,
            )
            await db.commit()
            return cursor.lastrowid or 0

    async def get_vacancies(
        self,
        only_active: bool = True,
        work_format: str | None = None,
        category: str | None = None,
    ) -> list[dict[str, Any]]:
        if self.is_pg:
            query = "SELECT * FROM vacancies WHERE 1=1"
            params: list[Any] = []
            if only_active:
                query += " AND is_active = 1"
            if work_format:
                params.append(work_format)
                query += f" AND work_format = ${len(params)}"
            if category:
                params.append(category)
                query += f" AND category = ${len(params)}"
            query += " ORDER BY id DESC"
            async with self._pg_pool.acquire() as conn:
                rows = await conn.fetch(query, *params)
                return [dict(r) for r in rows]

        query = "SELECT * FROM vacancies WHERE 1=1"
        params = []
        if only_active:
            query += " AND is_active = 1"
        if work_format:
            query += " AND work_format = ?"
            params.append(work_format)
        if category:
            query += " AND category = ?"
            params.append(category)
        query += " ORDER BY id DESC"

        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute(query, params) as cursor:
                rows = await cursor.fetchall()
                return [dict(r) for r in rows]

    async def get_vacancy(self, vacancy_id: int) -> dict[str, Any] | None:
        if self.is_pg:
            async with self._pg_pool.acquire() as conn:
                row = await conn.fetchrow(
                    "SELECT * FROM vacancies WHERE id = $1", vacancy_id
                )
                return dict(row) if row else None

        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute(
                "SELECT * FROM vacancies WHERE id = ?", (vacancy_id,)
            ) as cursor:
                row = await cursor.fetchone()
                return dict(row) if row else None

    async def toggle_vacancy_status(self, vacancy_id: int) -> int | None:
        if self.is_pg:
            async with self._pg_pool.acquire() as conn:
                row = await conn.fetchrow(
                    "SELECT is_active FROM vacancies WHERE id = $1", vacancy_id
                )
                if not row:
                    return None
                new_status = 0 if row["is_active"] == 1 else 1
                await conn.execute(
                    "UPDATE vacancies SET is_active = $1 WHERE id = $2",
                    new_status,
                    vacancy_id,
                )
                return new_status

        async with aiosqlite.connect(self.db_path) as db:
            async with db.execute(
                "SELECT is_active FROM vacancies WHERE id = ?", (vacancy_id,)
            ) as cursor:
                row = await cursor.fetchone()
                if not row:
                    return None
                new_status = 0 if row[0] == 1 else 1
            await db.execute(
                "UPDATE vacancies SET is_active = ? WHERE id = ?",
                (new_status, vacancy_id),
            )
            await db.commit()
            return new_status

    async def delete_vacancy(self, vacancy_id: int) -> None:
        if self.is_pg:
            async with self._pg_pool.acquire() as conn:
                await conn.execute("DELETE FROM vacancies WHERE id = $1", vacancy_id)
            return

        async with aiosqlite.connect(self.db_path) as db:
            await db.execute("DELETE FROM vacancies WHERE id = ?", (vacancy_id,))
            await db.commit()

    # ---------- Applications ----------

    async def add_application(
        self, vacancy_id: int, user_id: int, message: str
    ) -> int:
        if self.is_pg:
            async with self._pg_pool.acquire() as conn:
                row = await conn.fetchrow(
                    """
                    INSERT INTO applications (vacancy_id, user_id, message)
                    VALUES ($1, $2, $3)
                    RETURNING id
                    """,
                    vacancy_id,
                    user_id,
                    message,
                )
                return int(row["id"]) if row else 0

        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute(
                """
                INSERT INTO applications (vacancy_id, user_id, message)
                VALUES (?, ?, ?)
                """,
                (vacancy_id, user_id, message),
            )
            await db.commit()
            return cursor.lastrowid or 0

    async def has_applied(self, vacancy_id: int, user_id: int) -> bool:
        if self.is_pg:
            async with self._pg_pool.acquire() as conn:
                row = await conn.fetchrow(
                    "SELECT 1 FROM applications WHERE vacancy_id = $1 AND user_id = $2 LIMIT 1",
                    vacancy_id,
                    user_id,
                )
                return row is not None

        async with aiosqlite.connect(self.db_path) as db:
            async with db.execute(
                "SELECT 1 FROM applications WHERE vacancy_id = ? AND user_id = ? LIMIT 1",
                (vacancy_id, user_id),
            ) as cursor:
                return await cursor.fetchone() is not None

    async def get_user_applications(self, user_id: int) -> list[dict[str, Any]]:
        sql = """
            SELECT a.*, v.title AS vacancy_title, v.company AS company
            FROM applications a
            JOIN vacancies v ON a.vacancy_id = v.id
            WHERE a.user_id = {ph}
            ORDER BY a.id DESC
        """
        if self.is_pg:
            async with self._pg_pool.acquire() as conn:
                rows = await conn.fetch(sql.format(ph="$1"), user_id)
                return [dict(r) for r in rows]

        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute(sql.format(ph="?"), (user_id,)) as cursor:
                rows = await cursor.fetchall()
                return [dict(r) for r in rows]

    async def get_recent_applications(self, limit: int = 15) -> list[dict[str, Any]]:
        sql = """
            SELECT a.*, v.title AS vacancy_title, v.company AS company,
                   u.full_name, u.username, u.phone
            FROM applications a
            JOIN vacancies v ON a.vacancy_id = v.id
            JOIN users u ON a.user_id = u.telegram_id
            ORDER BY a.id DESC
            LIMIT {ph}
        """
        if self.is_pg:
            async with self._pg_pool.acquire() as conn:
                rows = await conn.fetch(sql.format(ph="$1"), limit)
                return [dict(r) for r in rows]

        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute(sql.format(ph="?"), (limit,)) as cursor:
                rows = await cursor.fetchall()
                return [dict(r) for r in rows]

    async def update_application_status(self, app_id: int, status: str) -> None:
        if self.is_pg:
            async with self._pg_pool.acquire() as conn:
                await conn.execute(
                    "UPDATE applications SET status = $1 WHERE id = $2",
                    status,
                    app_id,
                )
            return

        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                "UPDATE applications SET status = ? WHERE id = ?",
                (status, app_id),
            )
            await db.commit()

    # ---------- Inquiries (Сұрақ-жауап) ----------

    async def add_inquiry(self, vacancy_id: int, user_id: int, question: str) -> int:
        if self.is_pg:
            async with self._pg_pool.acquire() as conn:
                row = await conn.fetchrow(
                    """
                    INSERT INTO inquiries (vacancy_id, user_id, question)
                    VALUES ($1, $2, $3)
                    RETURNING id
                    """,
                    vacancy_id,
                    user_id,
                    question,
                )
                return int(row["id"]) if row else 0

        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute(
                """
                INSERT INTO inquiries (vacancy_id, user_id, question)
                VALUES (?, ?, ?)
                """,
                (vacancy_id, user_id, question),
            )
            await db.commit()
            return cursor.lastrowid or 0

    async def set_inquiry_answer(self, inquiry_id: int, answer: str) -> None:
        if self.is_pg:
            async with self._pg_pool.acquire() as conn:
                await conn.execute(
                    "UPDATE inquiries SET answer = $1 WHERE id = $2",
                    answer,
                    inquiry_id,
                )
            return

        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                "UPDATE inquiries SET answer = ? WHERE id = ?",
                (answer, inquiry_id),
            )
            await db.commit()

    async def get_recent_inquiries(self, limit: int = 15) -> list[dict[str, Any]]:
        sql = """
            SELECT i.*, v.title AS vacancy_title, v.company AS company,
                   u.full_name, u.username
            FROM inquiries i
            JOIN vacancies v ON i.vacancy_id = v.id
            JOIN users u ON i.user_id = u.telegram_id
            ORDER BY i.id DESC
            LIMIT {ph}
        """
        if self.is_pg:
            async with self._pg_pool.acquire() as conn:
                rows = await conn.fetch(sql.format(ph="$1"), limit)
                return [dict(r) for r in rows]

        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute(sql.format(ph="?"), (limit,)) as cursor:
                rows = await cursor.fetchall()
                return [dict(r) for r in rows]

    # ---------- Stats ----------

    async def get_stats(self) -> dict[str, int]:
        queries = (
            ("users", "SELECT COUNT(*) FROM users"),
            ("active_vacancies", "SELECT COUNT(*) FROM vacancies WHERE is_active = 1"),
            ("total_vacancies", "SELECT COUNT(*) FROM vacancies"),
            ("applications", "SELECT COUNT(*) FROM applications"),
            ("inquiries", "SELECT COUNT(*) FROM inquiries"),
        )
        if self.is_pg:
            async with self._pg_pool.acquire() as conn:
                return {
                    key: int(await conn.fetchval(sql) or 0)
                    for key, sql in queries
                }

        async with aiosqlite.connect(self.db_path) as db:
            stats = {}
            for key, sql in queries:
                async with db.execute(sql) as cursor:
                    row = await cursor.fetchone()
                    stats[key] = row[0] if row else 0
            return stats
