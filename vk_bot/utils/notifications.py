"""Рассылка уведомлений пользователям."""
import asyncio
from vkbottle import API
from database.keys import get_active_user_ids

# Задержка между сообщениями (секунды) во избежание флуд-бана VK API
MESSAGE_DELAY = 0.5


async def notify_all_users(api: API, message: str) -> None:
    """Рассылает уведомление всем активированным пользователям."""
    user_ids = await get_active_user_ids()
    for user_id in user_ids:
        try:
            await api.messages.send(
                user_id=user_id,
                message=message,
                random_id=0,
            )
        except Exception:
            # Пропускаем ошибки отправки (пользователь мог заблокировать бота и т.д.)
            pass
        await asyncio.sleep(MESSAGE_DELAY)


async def notify_user(api: API, user_id: int, message: str) -> None:
    """Отправляет уведомление конкретному пользователю."""
    try:
        await api.messages.send(
            user_id=user_id,
            message=message,
            random_id=0,
        )
    except Exception:
        pass
