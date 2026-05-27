import aiosqlite
import os
from config import DB_PATH


async def init_db() -> None:
    """Создаёт таблицы в БД, если они не существуют. Добавляет новые колонки при обновлении."""
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)

    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS keys (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                value TEXT NOT NULL UNIQUE,
                is_active BOOLEAN NOT NULL DEFAULT 0,
                user_id INTEGER,
                created_at DATETIME NOT NULL DEFAULT (datetime('now', 'localtime')),
                activated_at DATETIME
            )
        """)

        await db.execute("""
            CREATE TABLE IF NOT EXISTS connections (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                key_id INTEGER NOT NULL UNIQUE,
                vpn_url TEXT,
                vpn_qr_path TEXT,
                bs_url TEXT,
                bs_qr_path TEXT,
                hyst_url TEXT,
                hyst_qr_path TEXT,
                FOREIGN KEY (key_id) REFERENCES keys(id) ON DELETE CASCADE
            )
        """)

        await db.execute("""
            CREATE TABLE IF NOT EXISTS statuses (
                id INTEGER PRIMARY KEY DEFAULT 1,
                vpn TEXT NOT NULL DEFAULT 'unknown',
                bs TEXT NOT NULL DEFAULT 'unknown',
                hyst TEXT NOT NULL DEFAULT 'unknown'
            )
        """)

        # --- Миграции: добавляем новые колонки, если таблица уже существует ---
        # (выполняем ДО INSERT, чтобы колонки существовали к моменту вставки)

        cursor = await db.execute("PRAGMA table_info(connections)")
        columns = [row[1] for row in await cursor.fetchall()]

        if "hyst_url" not in columns:
            await db.execute("ALTER TABLE connections ADD COLUMN hyst_url TEXT")
        if "hyst_qr_path" not in columns:
            await db.execute("ALTER TABLE connections ADD COLUMN hyst_qr_path TEXT")

        cursor = await db.execute("PRAGMA table_info(statuses)")
        columns = [row[1] for row in await cursor.fetchall()]

        if "hyst" not in columns:
            await db.execute("ALTER TABLE statuses ADD COLUMN hyst TEXT NOT NULL DEFAULT 'unknown'")

        # --- Гарантируем, что строка статусов существует ---
        # После миграций колонка hyst гарантированно есть
        await db.execute("""
            INSERT OR IGNORE INTO statuses (id, vpn, bs, hyst) VALUES (1, 'unknown', 'unknown', 'unknown')
        """)

        await db.commit()


async def get_connection() -> aiosqlite.Connection:
    """Возвращает соединение с БД."""
    return await aiosqlite.connect(DB_PATH)
