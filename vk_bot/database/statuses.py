"""Чтение/запись глобальных статусов сервисов."""
import aiosqlite
from config import DB_PATH

STATUS_MAP = {
    "working": "✅ Работает",
    "not_working": "❌ Не работает",
    "unknown": "⚠️ Статус уточняется",
}

VALID_STATUSES = ("working", "not_working", "unknown")

SERVICE_LABELS = {
    "vpn": "VPN",
    "bs": "Обход блокировок",
    "hyst": "Hysteria v2",
}


async def get_statuses() -> dict:
    """Возвращает текущие статусы всех сервисов."""
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute("SELECT * FROM statuses WHERE id = 1")
        row = await cursor.fetchone()
        return dict(row) if row else {"vpn": "unknown", "bs": "unknown", "hyst": "unknown"}


async def set_vpn_status(status: str) -> bool:
    if status not in VALID_STATUSES:
        return False
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("UPDATE statuses SET vpn = ? WHERE id = 1", (status,))
        await db.commit()
        return True


async def set_bs_status(status: str) -> bool:
    if status not in VALID_STATUSES:
        return False
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("UPDATE statuses SET bs = ? WHERE id = 1", (status,))
        await db.commit()
        return True


async def set_hyst_status(status: str) -> bool:
    if status not in VALID_STATUSES:
        return False
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("UPDATE statuses SET hyst = ? WHERE id = 1", (status,))
        await db.commit()
        return True


def format_status(status_code: str) -> str:
    return STATUS_MAP.get(status_code, "⚠️ Статус уточняется")
