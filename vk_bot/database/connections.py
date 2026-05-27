"""CRUD для таблицы connections."""
import aiosqlite
from config import DB_PATH


async def get_connection_by_key(key_id: int) -> dict | None:
    """Возвращает данные подключения для ключа."""
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute("SELECT * FROM connections WHERE key_id = ?", (key_id,))
        row = await cursor.fetchone()
        return dict(row) if row else None


async def ensure_connection(key_id: int) -> dict:
    """Гарантирует существование записи подключения. Возвращает её."""
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute("SELECT * FROM connections WHERE key_id = ?", (key_id,))
        row = await cursor.fetchone()
        if row:
            return dict(row)

        await db.execute("INSERT INTO connections (key_id) VALUES (?)", (key_id,))
        await db.commit()

        cursor = await db.execute("SELECT * FROM connections WHERE key_id = ?", (key_id,))
        row = await cursor.fetchone()
        return dict(row)


async def set_vpn_url(key_id: int, url: str) -> bool:
    await ensure_connection(key_id)
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("UPDATE connections SET vpn_url = ? WHERE key_id = ?", (url, key_id))
        await db.commit()
        return True


async def set_vpn_qr_path(key_id: int, path: str) -> bool:
    await ensure_connection(key_id)
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("UPDATE connections SET vpn_qr_path = ? WHERE key_id = ?", (path, key_id))
        await db.commit()
        return True


async def set_bs_url(key_id: int, url: str) -> bool:
    await ensure_connection(key_id)
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("UPDATE connections SET bs_url = ? WHERE key_id = ?", (url, key_id))
        await db.commit()
        return True


async def set_bs_qr_path(key_id: int, path: str) -> bool:
    await ensure_connection(key_id)
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("UPDATE connections SET bs_qr_path = ? WHERE key_id = ?", (path, key_id))
        await db.commit()
        return True


async def set_hyst_url(key_id: int, url: str) -> bool:
    await ensure_connection(key_id)
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("UPDATE connections SET hyst_url = ? WHERE key_id = ?", (url, key_id))
        await db.commit()
        return True


async def set_hyst_qr_path(key_id: int, path: str) -> bool:
    await ensure_connection(key_id)
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("UPDATE connections SET hyst_qr_path = ? WHERE key_id = ?", (path, key_id))
        await db.commit()
        return True


async def get_vpn_url(key_id: int) -> str | None:
    conn = await get_connection_by_key(key_id)
    return conn.get("vpn_url") if conn else None


async def get_vpn_qr_path(key_id: int) -> str | None:
    conn = await get_connection_by_key(key_id)
    return conn.get("vpn_qr_path") if conn else None


async def get_bs_url(key_id: int) -> str | None:
    conn = await get_connection_by_key(key_id)
    return conn.get("bs_url") if conn else None


async def get_bs_qr_path(key_id: int) -> str | None:
    conn = await get_connection_by_key(key_id)
    return conn.get("bs_qr_path") if conn else None


async def get_hyst_url(key_id: int) -> str | None:
    conn = await get_connection_by_key(key_id)
    return conn.get("hyst_url") if conn else None


async def get_hyst_qr_path(key_id: int) -> str | None:
    conn = await get_connection_by_key(key_id)
    return conn.get("hyst_qr_path") if conn else None
