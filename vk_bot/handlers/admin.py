"""Хендлеры для администратора."""
import os
from vkbottle import Bot
from vkbottle.bot import Message
from config import ADMIN_IDS, MEDIA_PATH
from database.keys import (
    create_key,
    get_all_keys,
    get_key_by_id,
    revoke_key,
    delete_key,
    get_key_by_user,
)
from database.connections import (
    set_vpn_url,
    set_vpn_qr_path,
    set_bs_url,
    set_bs_qr_path,
    set_hyst_url,
    set_hyst_qr_path,
    get_connection_by_key,
    get_vpn_url,
    get_bs_url,
    get_hyst_url,
)
from database.statuses import (
    get_statuses,
    set_vpn_status,
    set_bs_status,
    set_hyst_status,
    format_status,
    VALID_STATUSES,
)
from keyboards.user_kb import main_menu_kb
from keyboards.admin_kb import (
    admin_main_kb,
    admin_keys_kb,
    admin_statuses_kb,
    status_select_kb,
    conn_key_list_kb,
    conn_service_kb,
    conn_actions_kb,
    conn_cancel_kb,
    key_list_kb,
    key_detail_kb,
)
from utils.qr_generator import generate_qr
from utils.notifications import notify_all_users, notify_user

# Множество администраторов, ожидающих ввода (для пошаговых команд)
# Доступно из user.py для обработки в едином fallback-хендлере
admin_awaiting: dict[int, str] = {}  # user_id -> состояние


def register_admin_handlers(bot: Bot) -> None:
    """Регистрирует хендлеры администратора."""

    def is_admin(user_id: int) -> bool:
        return user_id in ADMIN_IDS

    # --- Команды управления ключами ---

    @bot.on.private_message(text="/addkey <name>")
    async def addkey_handler(message: Message, name: str):
        if not is_admin(message.from_id):
            return

        key = await create_key(name)
        if key:
            text = (
                "✅ Ключ создан:\n"
                f"Название: {key['name']}\n"
                f"Ключ: {key['value']}"
            )
        else:
            text = "❌ Ошибка при создании ключа."

        await message.answer(text, keyboard=admin_keys_kb())

    @bot.on.private_message(text="/listkeys")
    async def listkeys_handler(message: Message):
        if not is_admin(message.from_id):
            return

        keys = await get_all_keys()
        if not keys:
            await message.answer("📋 Список ключей пуст.", keyboard=admin_keys_kb())
            return

        lines = []
        for k in keys:
            status = "✅ Активен" if k["is_active"] else "⏳ Неактивен"
            user_info = f" (пользователь: {k['user_id']})" if k["user_id"] else ""
            lines.append(f"#{k['id']} — {k['name']} | {status}{user_info}")

        text = "📋 Список ключей:\n\n" + "\n".join(lines)
        await message.answer(text, keyboard=admin_keys_kb())

    @bot.on.private_message(text="/keyinfo <key_id>")
    async def keyinfo_handler(message: Message, key_id: str):
        if not is_admin(message.from_id):
            return

        try:
            kid = int(key_id)
        except ValueError:
            await message.answer("❌ key_id должен быть числом.")
            return

        key = await get_key_by_id(kid)
        if not key:
            await message.answer("❌ Ключ не найден.")
            return

        conn = await get_connection_by_key(kid)
        status = "Активен" if key["is_active"] else "Неактивен"
        user_info = f"\nПользователь: {key['user_id']}" if key["user_id"] else ""
        activated_info = f"\nАктивирован: {key['activated_at']}" if key["activated_at"] else ""

        vpn_url = conn.get("vpn_url", "—") if conn else "—"
        bs_url = conn.get("bs_url", "—") if conn else "—"
        hyst_url = conn.get("hyst_url", "—") if conn else "—"

        text = (
            f"🔑 Ключ #{key['id']}\n"
            f"Название: {key['name']}\n"
            f"Значение: {key['value']}\n"
            f"Статус: {status}"
            f"{user_info}"
            f"{activated_info}\n"
            f"Создан: {key['created_at']}\n\n"
            f"VPN ссылка: {vpn_url}\n"
            f"Обход БС ссылка: {bs_url}\n"
            f"Hysteria v2 ссылка: {hyst_url}"
        )
        await message.answer(text, keyboard=admin_keys_kb())

    @bot.on.private_message(text="/deletekey <key_id>")
    async def deletekey_handler(message: Message, key_id: str):
        if not is_admin(message.from_id):
            return

        try:
            kid = int(key_id)
        except ValueError:
            await message.answer("❌ key_id должен быть числом.")
            return

        # Уведомляем пользователя перед удалением
        key = await get_key_by_id(kid)
        if key and key["user_id"]:
            try:
                await notify_user(
                    bot.api,
                    key["user_id"],
                    "⛔ Ваш ключ доступа был удалён администратором. Доступ к сервисам закрыт.",
                )
            except Exception:
                pass

        success = await delete_key(kid)
        if success:
            await message.answer("✅ Ключ удалён.", keyboard=admin_keys_kb())
        else:
            await message.answer("❌ Ошибка при удалении ключа.", keyboard=admin_keys_kb())

    @bot.on.private_message(text="/revokekey <key_id>")
    async def revokekey_handler(message: Message, key_id: str):
        if not is_admin(message.from_id):
            return

        try:
            kid = int(key_id)
        except ValueError:
            await message.answer("❌ key_id должен быть числом.")
            return

        key = await get_key_by_id(kid)
        if not key:
            await message.answer("❌ Ключ не найден.")
            return

        # Уведомляем пользователя
        if key["user_id"]:
            try:
                await notify_user(
                    bot.api,
                    key["user_id"],
                    "⛔ Ваш ключ доступа был деактивирован администратором. Доступ к сервисам закрыт.",
                )
            except Exception:
                pass

        await revoke_key(kid)
        await message.answer("✅ Ключ деактивирован.", keyboard=admin_keys_kb())

    # --- Управление данными подключения ---

    @bot.on.private_message(text="/setvpnurl <key_id> <url>")
    async def setvpnurl_handler(message: Message, key_id: str, url: str):
        if not is_admin(message.from_id):
            return

        try:
            kid = int(key_id)
        except ValueError:
            await message.answer("❌ key_id должен быть числом.")
            return

        key = await get_key_by_id(kid)
        if not key:
            await message.answer("❌ Ключ не найден.")
            return

        await set_vpn_url(kid, url)

        # Проверяем, есть ли уже QR
        conn = await get_connection_by_key(kid)
        qr_path = conn.get("vpn_qr_path") if conn else None

        if not qr_path:
            # Предлагаем сгенерировать QR
            admin_awaiting[message.from_id] = f"gen_vpn_qr:{kid}"
            await message.answer(
                f"✅ VPN ссылка установлена.\n\n"
                f"QR-код для VPN ещё не задан. Сгенерировать его из ссылки?\n"
                f"Напишите «да» для генерации или «нет» для пропуска.",
                keyboard=admin_main_kb(),
            )
        else:
            await message.answer("✅ VPN ссылка установлена.", keyboard=admin_main_kb())
            # Уведомляем пользователя
            if key["user_id"]:
                await _notify_connection_update(bot, key["user_id"], "VPN")

    @bot.on.private_message(text="/setbsurl <key_id> <url>")
    async def setbsurl_handler(message: Message, key_id: str, url: str):
        if not is_admin(message.from_id):
            return

        try:
            kid = int(key_id)
        except ValueError:
            await message.answer("❌ key_id должен быть числом.")
            return

        key = await get_key_by_id(kid)
        if not key:
            await message.answer("❌ Ключ не найден.")
            return

        await set_bs_url(kid, url)

        conn = await get_connection_by_key(kid)
        qr_path = conn.get("bs_qr_path") if conn else None

        if not qr_path:
            admin_awaiting[message.from_id] = f"gen_bs_qr:{kid}"
            await message.answer(
                f"✅ Ссылка обхода блокировок установлена.\n\n"
                f"QR-код для обхода ещё не задан. Сгенерировать его из ссылки?\n"
                f"Напишите «да» для генерации или «нет» для пропуска.",
                keyboard=admin_main_kb(),
            )
        else:
            await message.answer("✅ Ссылка обхода блокировок установлена.", keyboard=admin_main_kb())
            if key["user_id"]:
                await _notify_connection_update(bot, key["user_id"], "Обход блокировок")

    @bot.on.private_message(text="/genvpnqr <key_id>")
    async def genvpnqr_handler(message: Message, key_id: str):
        if not is_admin(message.from_id):
            return

        try:
            kid = int(key_id)
        except ValueError:
            await message.answer("❌ key_id должен быть числом.")
            return

        url = await get_vpn_url(kid)
        if not url:
            await message.answer("❌ VPN ссылка не задана. Сначала установите её командой /setvpnurl.")
            return

        qr_path = generate_qr(url, kid, "vpn")
        await set_vpn_qr_path(kid, qr_path)
        await message.answer("✅ QR-код для VPN сгенерирован.", keyboard=admin_main_kb())

        key = await get_key_by_id(kid)
        if key and key["user_id"]:
            await _notify_connection_update(bot, key["user_id"], "VPN")

    @bot.on.private_message(text="/genbsqr <key_id>")
    async def genbsqr_handler(message: Message, key_id: str):
        if not is_admin(message.from_id):
            return

        try:
            kid = int(key_id)
        except ValueError:
            await message.answer("❌ key_id должен быть числом.")
            return

        url = await get_bs_url(kid)
        if not url:
            await message.answer(
                "❌ Ссылка обхода блокировок не задана. Сначала установите её командой /setbsurl."
            )
            return

        qr_path = generate_qr(url, kid, "bs")
        await set_bs_qr_path(kid, qr_path)
        await message.answer("✅ QR-код для обхода блокировок сгенерирован.", keyboard=admin_main_kb())

        key = await get_key_by_id(kid)
        if key and key["user_id"]:
            await _notify_connection_update(bot, key["user_id"], "Обход блокировок")

    # --- Команда /setvpnqr с вложением ---

    @bot.on.private_message(text="/setvpnqr <key_id>")
    async def setvpnqr_handler(message: Message, key_id: str):
        if not is_admin(message.from_id):
            return

        try:
            kid = int(key_id)
        except ValueError:
            await message.answer("❌ key_id должен быть числом.")
            return

        photo_attachments = message.get_photo_attachments()
        if not photo_attachments:
            await message.answer("❌ Прикрепите изображение QR-кода к сообщению.")
            return

        # Скачиваем фото через VK API
        try:
            photo = photo_attachments[0]
            # Используем images (PhotosImage) — есть url напрямую
            if photo.images:
                photo_url = photo.images[-1].url
            elif photo.sizes:
                max_size = max(photo.sizes, key=lambda s: (s.width or 0) * (s.height or 0))
                photo_url = max_size.url
            else:
                await message.answer("❌ Не удалось получить URL изображения.")
                return

            os.makedirs(MEDIA_PATH, exist_ok=True)
            filepath = os.path.join(MEDIA_PATH, f"key_{kid}_vpn.png")

            # Скачиваем файл
            import aiohttp
            async with aiohttp.ClientSession() as session:
                async with session.get(photo_url) as resp:
                    if resp.status == 200:
                        with open(filepath, "wb") as f:
                            f.write(await resp.read())
                    else:
                        await message.answer("❌ Не удалось скачать изображение.")
                        return

            await set_vpn_qr_path(kid, filepath)
            await message.answer("✅ QR-код для VPN загружен.", keyboard=admin_main_kb())

            key = await get_key_by_id(kid)
            if key and key["user_id"]:
                await _notify_connection_update(bot, key["user_id"], "VPN")

        except Exception:
            await message.answer("❌ Произошла ошибка при загрузке QR-кода.")

    @bot.on.private_message(text="/setbsqr <key_id>")
    async def setbsqr_handler(message: Message, key_id: str):
        if not is_admin(message.from_id):
            return

        try:
            kid = int(key_id)
        except ValueError:
            await message.answer("❌ key_id должен быть числом.")
            return

        photo_attachments = message.get_photo_attachments()
        if not photo_attachments:
            await message.answer("❌ Прикрепите изображение QR-кода к сообщению.")
            return

        try:
            photo = photo_attachments[0]
            if photo.images:
                photo_url = photo.images[-1].url
            elif photo.sizes:
                max_size = max(photo.sizes, key=lambda s: (s.width or 0) * (s.height or 0))
                photo_url = max_size.url
            else:
                await message.answer("❌ Не удалось получить URL изображения.")
                return

            os.makedirs(MEDIA_PATH, exist_ok=True)
            filepath = os.path.join(MEDIA_PATH, f"key_{kid}_bs.png")

            import aiohttp
            async with aiohttp.ClientSession() as session:
                async with session.get(photo_url) as resp:
                    if resp.status == 200:
                        with open(filepath, "wb") as f:
                            f.write(await resp.read())
                    else:
                        await message.answer("❌ Не удалось скачать изображение.")
                        return

            await set_bs_qr_path(kid, filepath)
            await message.answer("✅ QR-код для обхода блокировок загружен.", keyboard=admin_main_kb())

            key = await get_key_by_id(kid)
            if key and key["user_id"]:
                await _notify_connection_update(bot, key["user_id"], "Обход блокировок")

        except Exception:
            await message.answer("❌ Произошла ошибка при загрузке QR-кода.")

    @bot.on.private_message(payload_contains={"action": "conn_set_url_hyst"})
    async def conn_set_url_hyst_handler(message: Message):
        if not is_admin(message.from_id):
            return
        payload = message.get_payload_json()
        key_id = int(payload.get("key_id", 0))
        admin_awaiting[message.from_id] = f"menu_set_hyst_url:{key_id}"
        await message.answer(
            "🔗 Отправьте ссылку для Hysteria v2 (или нажмите «Отмена»):",
            keyboard=conn_cancel_kb(),
        )

    @bot.on.private_message(payload_contains={"action": "conn_upload_qr_hyst"})
    async def conn_upload_qr_hyst_handler(message: Message):
        if not is_admin(message.from_id):
            return
        payload = message.get_payload_json()
        key_id = int(payload.get("key_id", 0))
        admin_awaiting[message.from_id] = f"menu_upload_hyst_qr:{key_id}"
        await message.answer(
            "📷 Отправьте изображение QR-кода для Hysteria v2 (или нажмите «Отмена»):",
            keyboard=conn_cancel_kb(),
        )

    @bot.on.private_message(payload_contains={"action": "conn_gen_qr_hyst"})
    async def conn_gen_qr_hyst_handler(message: Message):
        if not is_admin(message.from_id):
            return
        payload = message.get_payload_json()
        key_id = int(payload.get("key_id", 0))
        url = await get_hyst_url(key_id)
        if not url:
            await message.answer("❌ Ссылка Hysteria v2 не задана. Сначала задайте ссылку.", keyboard=conn_actions_kb(key_id, "hyst"))
            return
        qr_path = generate_qr(url, key_id, "hyst")
        await set_hyst_qr_path(key_id, qr_path)
        await message.answer("✅ QR-код для Hysteria v2 сгенерирован.", keyboard=conn_actions_kb(key_id, "hyst"))
        key = await get_key_by_id(key_id)
        if key and key["user_id"]:
            await _notify_connection_update(bot, key["user_id"], "Hysteria v2")

    # --- Hysteria v2 команды ---

    @bot.on.private_message(text="/sethysturl <key_id> <url>")
    async def sethysturl_handler(message: Message, key_id: str, url: str):
        if not is_admin(message.from_id):
            return

        try:
            kid = int(key_id)
        except ValueError:
            await message.answer("❌ key_id должен быть числом.")
            return

        key = await get_key_by_id(kid)
        if not key:
            await message.answer("❌ Ключ не найден.")
            return

        await set_hyst_url(kid, url)

        conn = await get_connection_by_key(kid)
        qr_path = conn.get("hyst_qr_path") if conn else None

        if not qr_path:
            admin_awaiting[message.from_id] = f"gen_hyst_qr:{kid}"
            await message.answer(
                "✅ Ссылка Hysteria v2 установлена.\n\n"
                "QR-код ещё не задан. Сгенерировать его из ссылки?\n"
                "Напишите «да» для генерации или «нет» для пропуска.",
                keyboard=admin_main_kb(),
            )
        else:
            await message.answer("✅ Ссылка Hysteria v2 установлена.", keyboard=admin_main_kb())
            if key["user_id"]:
                await _notify_connection_update(bot, key["user_id"], "Hysteria v2")

    @bot.on.private_message(text="/genhystqr <key_id>")
    async def genhystqr_handler(message: Message, key_id: str):
        if not is_admin(message.from_id):
            return

        try:
            kid = int(key_id)
        except ValueError:
            await message.answer("❌ key_id должен быть числом.")
            return

        url = await get_hyst_url(kid)
        if not url:
            await message.answer("❌ Ссылка Hysteria v2 не задана. Сначала установите её командой /sethysturl.")
            return

        qr_path = generate_qr(url, kid, "hyst")
        await set_hyst_qr_path(kid, qr_path)
        await message.answer("✅ QR-код для Hysteria v2 сгенерирован.", keyboard=admin_main_kb())

        key = await get_key_by_id(kid)
        if key and key["user_id"]:
            await _notify_connection_update(bot, key["user_id"], "Hysteria v2")

    @bot.on.private_message(text="/sethystqr <key_id>")
    async def sethystqr_handler(message: Message, key_id: str):
        if not is_admin(message.from_id):
            return

        try:
            kid = int(key_id)
        except ValueError:
            await message.answer("❌ key_id должен быть числом.")
            return

        photo_attachments = message.get_photo_attachments()
        if not photo_attachments:
            await message.answer("❌ Прикрепите изображение QR-кода к сообщению.")
            return

        try:
            photo = photo_attachments[0]
            if photo.images:
                photo_url = photo.images[-1].url
            elif photo.sizes:
                max_size = max(photo.sizes, key=lambda s: (s.width or 0) * (s.height or 0))
                photo_url = max_size.url
            else:
                await message.answer("❌ Не удалось получить URL изображения.")
                return

            os.makedirs(MEDIA_PATH, exist_ok=True)
            filepath = os.path.join(MEDIA_PATH, f"key_{kid}_hyst.png")

            import aiohttp
            async with aiohttp.ClientSession() as session:
                async with session.get(photo_url) as resp:
                    if resp.status == 200:
                        with open(filepath, "wb") as f:
                            f.write(await resp.read())
                    else:
                        await message.answer("❌ Не удалось скачать изображение.")
                        return

            await set_hyst_qr_path(kid, filepath)
            await message.answer("✅ QR-код для Hysteria v2 загружен.", keyboard=admin_main_kb())

            key = await get_key_by_id(kid)
            if key and key["user_id"]:
                await _notify_connection_update(bot, key["user_id"], "Hysteria v2")

        except Exception:
            await message.answer("❌ Произошла ошибка при загрузке QR-кода.")

    # --- Управление статусами ---

    @bot.on.private_message(text="/setstatus <service> <status>")
    async def setstatus_handler(message: Message, service: str, status: str):
        if not is_admin(message.from_id):
            return

        if status not in VALID_STATUSES:
            await message.answer(
                f"❌ Неверный статус. Допустимые значения: {', '.join(VALID_STATUSES)}"
            )
            return

        if service == "vpn":
            old_statuses = await get_statuses()
            await set_vpn_status(status)
            text = f"✅ Статус VPN изменён: {format_status(status)}"
            await message.answer(text, keyboard=admin_main_kb())

            # Уведомляем всех, если статус действительно изменился
            if old_statuses["vpn"] != status:
                await notify_all_users(
                    bot.api,
                    f"🔔 Обновление статуса\n\nСтатус VPN изменён: {format_status(status)}",
                )

        elif service == "bs":
            old_statuses = await get_statuses()
            await set_bs_status(status)
            text = f"✅ Статус обхода блокировок изменён: {format_status(status)}"
            await message.answer(text, keyboard=admin_main_kb())

            if old_statuses["bs"] != status:
                await notify_all_users(
                    bot.api,
                    f"🔔 Обновление статуса\n\nСтатус обхода блокировок изменён: {format_status(status)}",
                )

        elif service == "hyst":
            old_statuses = await get_statuses()
            await set_hyst_status(status)
            text = f"✅ Статус Hysteria v2 изменён: {format_status(status)}"
            await message.answer(text, keyboard=admin_main_kb())

            if old_statuses["hyst"] != status:
                await notify_all_users(
                    bot.api,
                    f"🔔 Обновление статуса\n\nСтатус Hysteria v2 изменён: {format_status(status)}",
                )

        else:
            await message.answer("❌ Неизвестный сервис. Используйте «vpn», «bs» или «hyst».")

    # --- Обработка кнопок админ-клавиатур ---

    @bot.on.private_message(payload={"action": "admin_keys"})
    async def admin_keys_btn_handler(message: Message):
        if not is_admin(message.from_id):
            return
        await message.answer("🔑 Управление ключами", keyboard=admin_keys_kb())

    @bot.on.private_message(payload={"action": "admin_addkey"})
    async def admin_addkey_btn_handler(message: Message):
        if not is_admin(message.from_id):
            return
        admin_awaiting[message.from_id] = "addkey"
        await message.answer(
            "Введите название для нового ключа (или напишите «отмена» для отмены):"
        )

    @bot.on.private_message(payload={"action": "admin_listkeys"})
    async def admin_listkeys_btn_handler(message: Message):
        if not is_admin(message.from_id):
            return
        keys = await get_all_keys()
        if not keys:
            await message.answer("📋 Список ключей пуст.", keyboard=admin_keys_kb())
            return
        await message.answer("📋 Выберите ключ для просмотра деталей:", keyboard=key_list_kb(keys))

    @bot.on.private_message(payload_contains={"action": "key_list_page"})
    async def key_list_page_handler(message: Message):
        if not is_admin(message.from_id):
            return
        payload = message.get_payload_json()
        page = int(payload.get("page", 1))
        keys = await get_all_keys()
        if not keys:
            await message.answer("📋 Список ключей пуст.", keyboard=admin_keys_kb())
            return
        await message.answer("📋 Выберите ключ:", keyboard=key_list_kb(keys, page=page))

    @bot.on.private_message(payload_contains={"action": "key_detail"})
    async def key_detail_handler(message: Message):
        if not is_admin(message.from_id):
            return
        payload = message.get_payload_json()
        key_id = int(payload.get("key_id", 0))
        key = await get_key_by_id(key_id)
        if not key:
            await message.answer("❌ Ключ не найден.")
            return

        conn = await get_connection_by_key(key_id)
        status = "✅ Активен" if key["is_active"] else "⏳ Неактивен"
        user_info = f"\nПользователь: {key['user_id']}" if key["user_id"] else ""
        activated_info = f"\nАктивирован: {key['activated_at']}" if key["activated_at"] else ""

        vpn_url = (conn.get("vpn_url") or "—") if conn else "—"
        bs_url = (conn.get("bs_url") or "—") if conn else "—"
        hyst_url = (conn.get("hyst_url") or "—") if conn else "—"

        text = (
            f"🔑 Ключ #{key['id']}\n"
            f"Название: {key['name']}\n"
            f"Значение: {key['value']}\n"
            f"Статус: {status}"
            f"{user_info}"
            f"{activated_info}\n"
            f"Создан: {key['created_at']}\n\n"
            f"VPN ссылка: {vpn_url}\n"
            f"Обход БС ссылка: {bs_url}\n"
            f"Hysteria v2 ссылка: {hyst_url}"
        )
        has_user = bool(key["user_id"])
        await message.answer(text, keyboard=key_detail_kb(key_id, key["is_active"], has_user))

    @bot.on.private_message(payload_contains={"action": "key_revoke"})
    async def key_revoke_handler(message: Message):
        if not is_admin(message.from_id):
            return
        payload = message.get_payload_json()
        key_id = int(payload.get("key_id", 0))
        key = await get_key_by_id(key_id)
        if not key:
            await message.answer("❌ Ключ не найден.", keyboard=admin_keys_kb())
            return
        if key["user_id"]:
            try:
                await notify_user(
                    bot.api,
                    key["user_id"],
                    "⛔ Ваш ключ доступа был деактивирован администратором. Доступ к сервисам закрыт.",
                )
            except Exception:
                pass
        await revoke_key(key_id)
        await message.answer("✅ Ключ деактивирован. Пользователь потерял доступ.", keyboard=admin_keys_kb())

    @bot.on.private_message(payload_contains={"action": "key_delete"})
    async def key_delete_handler(message: Message):
        if not is_admin(message.from_id):
            return
        payload = message.get_payload_json()
        key_id = int(payload.get("key_id", 0))
        key = await get_key_by_id(key_id)
        if key and key["user_id"]:
            try:
                await notify_user(
                    bot.api,
                    key["user_id"],
                    "⛔ Ваш ключ доступа был удалён администратором. Доступ к сервисам закрыт.",
                )
            except Exception:
                pass
        await delete_key(key_id)
        await message.answer("✅ Ключ удалён.", keyboard=admin_keys_kb())

    @bot.on.private_message(payload={"action": "admin_connections"})
    async def admin_connections_btn_handler(message: Message):
        if not is_admin(message.from_id):
            return
        keys = await get_all_keys()
        if not keys:
            await message.answer("📋 Нет ключей. Сначала создайте ключ в разделе «Управление ключами».", keyboard=admin_main_kb())
            return
        await message.answer("📡 Выберите ключ для настройки подключений:", keyboard=conn_key_list_kb(keys))

    @bot.on.private_message(payload_contains={"action": "conn_keys_page"})
    async def conn_keys_page_handler(message: Message):
        if not is_admin(message.from_id):
            return
        payload = message.get_payload_json()
        page = int(payload.get("page", 1))
        keys = await get_all_keys()
        if not keys:
            await message.answer("📋 Нет ключей.", keyboard=admin_main_kb())
            return
        await message.answer("📡 Выберите ключ:", keyboard=conn_key_list_kb(keys, page=page))

    @bot.on.private_message(payload_contains={"action": "conn_select_key"})
    async def conn_select_key_handler(message: Message):
        if not is_admin(message.from_id):
            return
        payload = message.get_payload_json()
        key_id = int(payload.get("key_id", 0))
        key = await get_key_by_id(key_id)
        if not key:
            await message.answer("❌ Ключ не найден.")
            return
        # Показываем текущие данные + выбор сервиса
        conn = await get_connection_by_key(key_id)
        vpn_url = (conn.get("vpn_url") or "—") if conn else "—"
        bs_url = (conn.get("bs_url") or "—") if conn else "—"
        hyst_url = (conn.get("hyst_url") or "—") if conn else "—"
        text = (
            f"🔑 Ключ #{key['id']} — {key['name']}\n\n"
            f"VPN ссылка: {vpn_url}\n"
            f"Обход БС ссылка: {bs_url}\n"
            f"Hysteria v2 ссылка: {hyst_url}\n\n"
            "Выберите сервис для настройки:"
        )
        await message.answer(text, keyboard=conn_service_kb(key_id))

    @bot.on.private_message(payload_contains={"action": "conn_vpn"})
    async def conn_vpn_handler(message: Message):
        if not is_admin(message.from_id):
            return
        payload = message.get_payload_json()
        key_id = int(payload.get("key_id", 0))
        await message.answer("VPN — выберите действие:", keyboard=conn_actions_kb(key_id, "vpn"))

    @bot.on.private_message(payload_contains={"action": "conn_bs"})
    async def conn_bs_handler(message: Message):
        if not is_admin(message.from_id):
            return
        payload = message.get_payload_json()
        key_id = int(payload.get("key_id", 0))
        await message.answer("Обход блокировок — выберите действие:", keyboard=conn_actions_kb(key_id, "bs"))

    @bot.on.private_message(payload_contains={"action": "conn_hyst"})
    async def conn_hyst_handler(message: Message):
        if not is_admin(message.from_id):
            return
        payload = message.get_payload_json()
        key_id = int(payload.get("key_id", 0))
        await message.answer("Hysteria v2 — выберите действие:", keyboard=conn_actions_kb(key_id, "hyst"))

    @bot.on.private_message(payload_contains={"action": "conn_set_url_vpn"})
    async def conn_set_url_vpn_handler(message: Message):
        if not is_admin(message.from_id):
            return
        payload = message.get_payload_json()
        key_id = int(payload.get("key_id", 0))
        admin_awaiting[message.from_id] = f"menu_set_vpn_url:{key_id}"
        await message.answer(
            "🔗 Отправьте ссылку для VPN (или нажмите «Отмена»):",
            keyboard=conn_cancel_kb(),
        )

    @bot.on.private_message(payload_contains={"action": "conn_set_url_bs"})
    async def conn_set_url_bs_handler(message: Message):
        if not is_admin(message.from_id):
            return
        payload = message.get_payload_json()
        key_id = int(payload.get("key_id", 0))
        admin_awaiting[message.from_id] = f"menu_set_bs_url:{key_id}"
        await message.answer(
            "🔗 Отправьте ссылку для обхода блокировок (или нажмите «Отмена»):",
            keyboard=conn_cancel_kb(),
        )

    @bot.on.private_message(payload_contains={"action": "conn_upload_qr_vpn"})
    async def conn_upload_qr_vpn_handler(message: Message):
        if not is_admin(message.from_id):
            return
        payload = message.get_payload_json()
        key_id = int(payload.get("key_id", 0))
        admin_awaiting[message.from_id] = f"menu_upload_vpn_qr:{key_id}"
        await message.answer(
            "📷 Отправьте изображение QR-кода для VPN (или нажмите «Отмена»):",
            keyboard=conn_cancel_kb(),
        )

    @bot.on.private_message(payload_contains={"action": "conn_upload_qr_bs"})
    async def conn_upload_qr_bs_handler(message: Message):
        if not is_admin(message.from_id):
            return
        payload = message.get_payload_json()
        key_id = int(payload.get("key_id", 0))
        admin_awaiting[message.from_id] = f"menu_upload_bs_qr:{key_id}"
        await message.answer(
            "📷 Отправьте изображение QR-кода для обхода блокировок (или нажмите «Отмена»):",
            keyboard=conn_cancel_kb(),
        )

    @bot.on.private_message(payload_contains={"action": "conn_gen_qr_vpn"})
    async def conn_gen_qr_vpn_handler(message: Message):
        if not is_admin(message.from_id):
            return
        payload = message.get_payload_json()
        key_id = int(payload.get("key_id", 0))
        url = await get_vpn_url(key_id)
        if not url:
            await message.answer("❌ VPN ссылка не задана. Сначала задайте ссылку.", keyboard=conn_actions_kb(key_id, "vpn"))
            return
        qr_path = generate_qr(url, key_id, "vpn")
        await set_vpn_qr_path(key_id, qr_path)
        await message.answer("✅ QR-код для VPN сгенерирован.", keyboard=conn_actions_kb(key_id, "vpn"))
        key = await get_key_by_id(key_id)
        if key and key["user_id"]:
            await _notify_connection_update(bot, key["user_id"], "VPN")

    @bot.on.private_message(payload_contains={"action": "conn_gen_qr_bs"})
    async def conn_gen_qr_bs_handler(message: Message):
        if not is_admin(message.from_id):
            return
        payload = message.get_payload_json()
        key_id = int(payload.get("key_id", 0))
        url = await get_bs_url(key_id)
        if not url:
            await message.answer("❌ Ссылка обхода блокировок не задана. Сначала задайте ссылку.", keyboard=conn_actions_kb(key_id, "bs"))
            return
        qr_path = generate_qr(url, key_id, "bs")
        await set_bs_qr_path(key_id, qr_path)
        await message.answer("✅ QR-код для обхода блокировок сгенерирован.", keyboard=conn_actions_kb(key_id, "bs"))
        key = await get_key_by_id(key_id)
        if key and key["user_id"]:
            await _notify_connection_update(bot, key["user_id"], "Обход блокировок")

    @bot.on.private_message(payload_contains={"action": "conn_back_service"})
    async def conn_back_service_handler(message: Message):
        if not is_admin(message.from_id):
            return
        payload = message.get_payload_json()
        key_id = int(payload.get("key_id", 0))
        key = await get_key_by_id(key_id)
        if not key:
            await message.answer("❌ Ключ не найден.", keyboard=admin_main_kb())
            return
        conn = await get_connection_by_key(key_id)
        vpn_url = (conn.get("vpn_url") or "—") if conn else "—"
        bs_url = (conn.get("bs_url") or "—") if conn else "—"
        hyst_url = (conn.get("hyst_url") or "—") if conn else "—"
        text = (
            f"🔑 Ключ #{key['id']} — {key['name']}\n\n"
            f"VPN ссылка: {vpn_url}\n"
            f"Обход БС ссылка: {bs_url}\n"
            f"Hysteria v2 ссылка: {hyst_url}\n\n"
            "Выберите сервис для настройки:"
        )
        await message.answer(text, keyboard=conn_service_kb(key_id))

    @bot.on.private_message(payload={"action": "conn_cancel"})
    async def conn_cancel_handler(message: Message):
        if not is_admin(message.from_id):
            return
        admin_awaiting.pop(message.from_id, None)
        await message.answer("❌ Действие отменено.", keyboard=admin_main_kb())

    @bot.on.private_message(payload={"action": "admin_statuses"})
    async def admin_statuses_btn_handler(message: Message):
        if not is_admin(message.from_id):
            return
        statuses = await get_statuses()
        text = (
            "📊 Текущие статусы:\n\n"
            f"VPN: {format_status(statuses['vpn'])}\n"
            f"Обход блокировок: {format_status(statuses['bs'])}\n"
            f"Hysteria v2: {format_status(statuses['hyst'])}"
        )
        await message.answer(text, keyboard=admin_statuses_kb())

    @bot.on.private_message(payload={"action": "admin_status_vpn"})
    async def admin_status_vpn_btn_handler(message: Message):
        if not is_admin(message.from_id):
            return
        await message.answer("Выберите статус VPN:", keyboard=status_select_kb("vpn"))

    @bot.on.private_message(payload={"action": "admin_status_bs"})
    async def admin_status_bs_btn_handler(message: Message):
        if not is_admin(message.from_id):
            return
        await message.answer("Выберите статус обхода блокировок:", keyboard=status_select_kb("bs"))

    @bot.on.private_message(payload={"action": "admin_status_hyst"})
    async def admin_status_hyst_btn_handler(message: Message):
        if not is_admin(message.from_id):
            return
        await message.answer("Выберите статус Hysteria v2:", keyboard=status_select_kb("hyst"))

    # --- Кнопки выбора статуса ---

    async def _handle_set_status(message: Message, service: str, status: str):
        """Общая логика установки статуса через кнопки."""
        if not is_admin(message.from_id):
            return
        from database.statuses import SERVICE_LABELS
        label = SERVICE_LABELS.get(service, service)

        if service == "vpn":
            old_statuses = await get_statuses()
            await set_vpn_status(status)
        elif service == "bs":
            old_statuses = await get_statuses()
            await set_bs_status(status)
        elif service == "hyst":
            old_statuses = await get_statuses()
            await set_hyst_status(status)
        else:
            return

        await message.answer(
            f"✅ Статус {label} изменён: {format_status(status)}",
            keyboard=admin_statuses_kb(),
        )
        if old_statuses.get(service) != status:
            await notify_all_users(
                bot.api,
                f"🔔 Обновление статуса\n\nСтатус {label} изменён: {format_status(status)}",
            )

    @bot.on.private_message(payload={"action": "set_vpn_working"})
    async def set_vpn_working_handler(message: Message):
        await _handle_set_status(message, "vpn", "working")

    @bot.on.private_message(payload={"action": "set_vpn_not_working"})
    async def set_vpn_not_working_handler(message: Message):
        await _handle_set_status(message, "vpn", "not_working")

    @bot.on.private_message(payload={"action": "set_vpn_unknown"})
    async def set_vpn_unknown_handler(message: Message):
        await _handle_set_status(message, "vpn", "unknown")

    @bot.on.private_message(payload={"action": "set_bs_working"})
    async def set_bs_working_handler(message: Message):
        await _handle_set_status(message, "bs", "working")

    @bot.on.private_message(payload={"action": "set_bs_not_working"})
    async def set_bs_not_working_handler(message: Message):
        await _handle_set_status(message, "bs", "not_working")

    @bot.on.private_message(payload={"action": "set_bs_unknown"})
    async def set_bs_unknown_handler(message: Message):
        await _handle_set_status(message, "bs", "unknown")

    @bot.on.private_message(payload={"action": "set_hyst_working"})
    async def set_hyst_working_handler(message: Message):
        await _handle_set_status(message, "hyst", "working")

    @bot.on.private_message(payload={"action": "set_hyst_not_working"})
    async def set_hyst_not_working_handler(message: Message):
        await _handle_set_status(message, "hyst", "not_working")

    @bot.on.private_message(payload={"action": "set_hyst_unknown"})
    async def set_hyst_unknown_handler(message: Message):
        await _handle_set_status(message, "hyst", "unknown")

    # --- Навигация админ-панели ---

    @bot.on.private_message(payload={"action": "back_admin_main"})
    async def back_admin_main_handler(message: Message):
        if not is_admin(message.from_id):
            return
        await message.answer("🛠 Админ-панель", keyboard=admin_main_kb())

    @bot.on.private_message(payload={"action": "back_admin_statuses"})
    async def back_admin_statuses_handler(message: Message):
        if not is_admin(message.from_id):
            return
        statuses = await get_statuses()
        text = (
            "📊 Текущие статусы:\n\n"
            f"VPN: {format_status(statuses['vpn'])}\n"
            f"Обход блокировок: {format_status(statuses['bs'])}\n"
            f"Hysteria v2: {format_status(statuses['hyst'])}"
        )
        await message.answer(text, keyboard=admin_statuses_kb())

    # --- Обработка пошагового ввода перенесена в единый fallback в user.py ---


async def _notify_connection_update(bot: Bot, user_id: int, service_name: str):
    """Отправляет уведомление об обновлении данных подключения."""
    await notify_user(
        bot.api,
        user_id,
        (
            "🔔 Ваши данные подключения обновлены\n\n"
            f"Обновлено: {service_name}\n"
            "Нажмите «Мои подключения», чтобы получить актуальные данные."
        ),
    )
