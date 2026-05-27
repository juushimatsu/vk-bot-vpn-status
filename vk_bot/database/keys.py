"""CRUD для таблицы keys."""
import aiosqlite
from datetime import datetime
from config import DB_PATH


async def create_key(name: str) -> dict | None:
    """Создаёт новый ключ с уникальным UUID. Возвращает словарь ключа."""
    import uuid
    value = str(uuid.uuid4())

    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute(
            "INSERT INTO keys (name, value) VALUES (?, ?)",
            (name, value),
        )
        key_id = cursor.lastrowid
        await db.commit()

        cursor = await db.execute("SELECT * FROM keys WHERE id = ?", (key_id,))
        row = await cursor.fetchone()
        return dict(row) if row else None


async def get_key_by_value(value: str) -> dict | None:
    """Находит ключ по его UUID-значению."""
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute("SELECT * FROM keys WHERE value = ?", (value,))
        row = await cursor.fetchone()
        return dict(row) if row else None


async def get_key_by_id(key_id: int) -> dict | None:
    """Находит ключ по ID."""
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute("SELECT * FROM keys WHERE id = ?", (key_id,))
        row = await cursor.fetchone()
        return dict(row) if row else None


async def get_key_by_user(user_id: int) -> dict | None:
    """Находит ключ, привязанный к пользователю."""
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute("SELECT * FROM keys WHERE user_id = ? AND is_active = 1", (user_id,))
        row = await cursor.fetchone()
        return dict(row) if row else None


async def activate_key(key_id: int, user_id: int) -> bool:
    """Активирует ключ: привязывает к user_id."""
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "UPDATE keys SET is_active = 1, user_id = ?, activated_at = ? WHERE id = ?",
            (user_id, datetime.now().strftime("%Y-%m-%d %H:%M:%S"), key_id),
        )
        await db.commit()
        return True


async def revoke_key(key_id: int) -> bool:
    """Деактивирует ключ: пользователь теряет доступ."""
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "UPDATE keys SET is_active = 0, user_id = NULL, activated_at = NULL WHERE id = ?",
            (key_id,),
        )
        await db.commit()
        return True


async def delete_key(key_id: int) -> bool:
    """Удаляет ключ полностью."""
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("DELETE FROM connections WHERE key_id = ?", (key_id,))
        await db.execute("DELETE FROM keys WHERE id = ?", (key_id,))
        await db.commit()
        return True


async def get_all_keys() -> list[dict]:
    """Возвращает список всех ключей."""
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute("SELECT * FROM keys ORDER BY id")
        rows = await cursor.fetchall()
        return [dict(row) for row in rows]


async def get_active_user_ids() -> list[int]:
    """Возвращает список user_id всех активированных пользователей."""
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute("SELECT DISTINCT user_id FROM keys WHERE is_active = 1 AND user_id IS NOT NULL")
        rows = await cursor.fetchall()
        return [row[0] for row in rows]
