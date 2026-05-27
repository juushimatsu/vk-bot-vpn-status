"""Хендлеры для обычных пользователей."""
import os
from vkbottle import Bot
from vkbottle.bot import Message
from vkbottle.tools import PhotoMessageUploader
from config import ADMIN_IDS, MEDIA_PATH
from database.keys import get_key_by_user, get_key_by_value, activate_key, create_key, get_key_by_id
from database.connections import (
    get_connection_by_key,
    get_vpn_url,
    get_vpn_qr_path,
    set_vpn_url,
    set_vpn_qr_path,
    get_bs_url,
    get_bs_qr_path,
    set_bs_url,
    set_bs_qr_path,
    get_hyst_url,
    get_hyst_qr_path,
    set_hyst_url,
    set_hyst_qr_path,
)
from database.statuses import get_statuses, format_status
from keyboards.user_kb import (
    main_menu_kb,
    connections_kb,
    service_detail_kb,
    empty_kb,
)
from keyboards.admin_kb import admin_main_kb, admin_keys_kb, conn_actions_kb, conn_cancel_kb
from handlers.admin import admin_awaiting
from utils.qr_generator import generate_qr

# Состояние ожидания ввода ключа для пользователей без активации
_awaiting_key: set[int] = set()


def _is_admin(user_id: int) -> bool:
    return user_id in ADMIN_IDS


def register_user_handlers(bot: Bot) -> None:
    """Регистрирует хендлеры пользователей."""

    @bot.on.private_message(text="/start")
    async def start_handler(message: Message):
        user_id = message.from_id

        # Админ получает админ-панель без ключа
        if _is_admin(user_id):
            await message.answer(
                "👋 Добро пожаловать, администратор!",
                keyboard=admin_main_kb(),
            )
            return

        key = await get_key_by_user(user_id)

        if key:
            await message.answer(
                "👋 Добро пожаловать! Вы уже авторизованы.",
                keyboard=main_menu_kb(),
            )
        else:
            _awaiting_key.add(user_id)
            await message.answer(
                "🔑 Добро пожаловать! Пожалуйста, введите ключ доступа для активации.",
                keyboard=empty_kb(),
            )

    @bot.on.private_message(text="/status")
    async def status_cmd_handler(message: Message):
        user_id = message.from_id

        if _is_admin(user_id):
            statuses = await get_statuses()
            text = (
                "📊 Текущие статусы:\n\n"
                f"VPN: {format_status(statuses['vpn'])}\n"
                f"Обход блокировок: {format_status(statuses['bs'])}\n"
                f"Hysteria v2: {format_status(statuses['hyst'])}"
            )
            await message.answer(text, keyboard=admin_main_kb())
            return

        key = await get_key_by_user(user_id)
        if not key:
            await message.answer("❌ Вы не авторизованы. Введите ключ доступа.")
            return

        statuses = await get_statuses()
        text = (
            "📊 Текущие статусы:\n\n"
            f"VPN: {format_status(statuses['vpn'])}\n"
            f"Обход блокировок: {format_status(statuses['bs'])}\n"
            f"Hysteria v2: {format_status(statuses['hyst'])}"
        )
        await message.answer(text, keyboard=main_menu_kb())

    @bot.on.private_message(text="/vpn")
    async def vpn_cmd_handler(message: Message):
        user_id = message.from_id
        key = await get_key_by_user(user_id)

        if not key:
            await message.answer("❌ Вы не авторизованы. Введите ключ доступа.")
            return

        await _send_vpn_info(message, key["id"])

    @bot.on.private_message(text="/bs")
    async def bs_cmd_handler(message: Message):
        user_id = message.from_id
        key = await get_key_by_user(user_id)

        if not key:
            await message.answer("❌ Вы не авторизованы. Введите ключ доступа.")
            return

        await _send_bs_info(message, key["id"])

    @bot.on.private_message(text="/hyst")
    async def hyst_cmd_handler(message: Message):
        user_id = message.from_id
        key = await get_key_by_user(user_id)

        if not key:
            await message.answer("❌ Вы не авторизованы. Введите ключ доступа.")
            return

        await _send_hyst_info(message, key["id"])

    @bot.on.private_message(text="/help")
    async def help_cmd_handler(message: Message):
        if _is_admin(message.from_id):
            text = (
                "📖 Доступные команды:\n\n"
                "/start — Главное меню (админ-панель)\n"
                "/status — Статусы сервисов\n"
                "/addkey <название> — Создать ключ\n"
                "/listkeys — Список ключей\n"
                "/keyinfo <key_id> — Информация о ключе\n"
                "/deletekey <key_id> — Удалить ключ\n"
                "/revokekey <key_id> — Деактивировать ключ\n"
                "/setvpnurl <key_id> <url> — Установить VPN ссылку\n"
                "/setbsurl <key_id> <url> — Установить ссылку обхода БС\n"
                "/genvpnqr <key_id> — Сгенерировать QR для VPN\n"
                "/genbsqr <key_id> — Сгенерировать QR для обхода БС\n"
                "/setvpnqr <key_id> + фото — Загрузить QR VPN\n"
                "/setbsqr <key_id> + фото — Загрузить QR обхода БС\n"
                "/setstatus <vpn|bs> <статус> — Изменить статус\n"
                "/help — Список команд"
            )
            await message.answer(text, keyboard=admin_main_kb())
            return

        text = (
            "📖 Доступные команды:\n\n"
            "/start — Главное меню\n"
            "/status — Статусы сервисов\n"
            "/vpn — Данные подключения VPN\n"
            "/bs — Данные подключения обхода блокировок\n"
            "/hyst — Данные подключения Hysteria v2\n"
            "/help — Список команд"
        )
        await message.answer(text, keyboard=main_menu_kb())

    # --- Обработка кнопок ---

    @bot.on.private_message(payload={"action": "back_main"})
    async def back_main_handler(message: Message):
        if _is_admin(message.from_id):
            await message.answer("📋 Главное меню", keyboard=admin_main_kb())
        else:
            await message.answer("📋 Главное меню", keyboard=main_menu_kb())

    @bot.on.private_message(payload_contains={"action": "back_user_menu"})
    async def back_user_menu_handler(message: Message):
        if _is_admin(message.from_id):
            await message.answer("📋 Главное меню", keyboard=admin_main_kb())
        else:
            await message.answer("📋 Главное меню", keyboard=main_menu_kb())

    @bot.on.private_message(text="📡 Мои подключения")
    async def connections_btn_handler(message: Message):
        user_id = message.from_id
        key = await get_key_by_user(user_id)

        if not key:
            await message.answer("❌ Вы не авторизованы.")
            return

        await message.answer("📡 Выберите сервис:", keyboard=connections_kb())

    @bot.on.private_message(text="🔴 Статус сервисов")
    async def status_btn_handler(message: Message):
        user_id = message.from_id
        key = await get_key_by_user(user_id)

        if not key:
            await message.answer("❌ Вы не авторизованы.")
            return

        statuses = await get_statuses()
        text = (
            "📊 Текущие статусы:\n\n"
            f"VPN: {format_status(statuses['vpn'])}\n"
            f"Обход блокировок: {format_status(statuses['bs'])}\n"
            f"Hysteria v2: {format_status(statuses['hyst'])}"
        )
        await message.answer(text, keyboard=main_menu_kb())

    @bot.on.private_message(payload={"action": "back_connections"})
    async def back_connections_handler(message: Message):
        await message.answer("📡 Выберите сервис:", keyboard=connections_kb())

    @bot.on.private_message(payload={"action": "vpn"})
    async def vpn_btn_handler(message: Message):
        await message.answer("VPN — выберите действие:", keyboard=service_detail_kb("vpn"))

    @bot.on.private_message(payload={"action": "bs"})
    async def bs_btn_handler(message: Message):
        await message.answer("Обход блокировок — выберите действие:", keyboard=service_detail_kb("bs"))

    @bot.on.private_message(payload={"action": "hyst"})
    async def hyst_btn_handler(message: Message):
        await message.answer("Hysteria v2 — выберите действие:", keyboard=service_detail_kb("hyst"))

    @bot.on.private_message(payload={"action": "vpn_link"})
    async def vpn_link_handler(message: Message):
        user_id = message.from_id
        key = await get_key_by_user(user_id)
        if not key:
            await message.answer("❌ Вы не авторизованы.")
            return
        await _send_vpn_info(message, key["id"])

    @bot.on.private_message(payload={"action": "vpn_qr"})
    async def vpn_qr_handler(message: Message):
        user_id = message.from_id
        key = await get_key_by_user(user_id)
        if not key:
            await message.answer("❌ Вы не авторизованы.")
            return
        await _send_vpn_qr(message, key["id"])

    @bot.on.private_message(payload={"action": "bs_link"})
    async def bs_link_handler(message: Message):
        user_id = message.from_id
        key = await get_key_by_user(user_id)
        if not key:
            await message.answer("❌ Вы не авторизованы.")
            return
        await _send_bs_info(message, key["id"])

    @bot.on.private_message(payload={"action": "bs_qr"})
    async def bs_qr_handler(message: Message):
        user_id = message.from_id
        key = await get_key_by_user(user_id)
        if not key:
            await message.answer("❌ Вы не авторизованы.")
            return
        await _send_bs_qr(message, key["id"])

    @bot.on.private_message(payload={"action": "hyst_link"})
    async def hyst_link_handler(message: Message):
        user_id = message.from_id
        key = await get_key_by_user(user_id)
        if not key:
            await message.answer("❌ Вы не авторизованы.")
            return
        await _send_hyst_info(message, key["id"])

    @bot.on.private_message(payload={"action": "hyst_qr"})
    async def hyst_qr_handler(message: Message):
        user_id = message.from_id
        key = await get_key_by_user(user_id)
        if not key:
            await message.answer("❌ Вы не авторизованы.")
            return
        await _send_hyst_qr(message, key["id"])

    # --- Обработка текстового ввода: админ-состояния, активация ключа ---

    @bot.on.private_message()
    async def text_handler(message: Message):
        user_id = message.from_id

        # --- Админ в режиме ожидания ввода ---
        if _is_admin(user_id):
            state = admin_awaiting.get(user_id)
            if state:
                text_raw = message.text.strip() if message.text else ""
                text = text_raw.lower()

                # Создание ключа
                if state == "addkey":
                    if text == "отмена":
                        admin_awaiting.pop(user_id, None)
                        await message.answer("❌ Создание ключа отменено.", keyboard=admin_keys_kb())
                        return
                    key = await create_key(text_raw)
                    if key:
                        await message.answer(
                            f"✅ Ключ создан:\nНазвание: {key['name']}\nКлюч: {key['value']}",
                            keyboard=admin_keys_kb(),
                        )
                    else:
                        await message.answer("❌ Ошибка при создании ключа.", keyboard=admin_keys_kb())
                    admin_awaiting.pop(user_id, None)
                    return

                # Ввод VPN ссылки через меню
                elif state.startswith("menu_set_vpn_url:"):
                    kid = int(state.split(":")[1])
                    key = await get_key_by_id(kid)
                    if not key:
                        admin_awaiting.pop(user_id, None)
                        await message.answer("❌ Ключ не найден.", keyboard=admin_main_kb())
                        return
                    url = text_raw
                    await set_vpn_url(kid, url)
                    # Проверяем QR
                    conn = await get_connection_by_key(kid)
                    qr_path = conn.get("vpn_qr_path") if conn else None
                    if not qr_path:
                        admin_awaiting[user_id] = f"gen_vpn_qr:{kid}"
                        await message.answer(
                            "✅ VPN ссылка установлена.\n\n"
                            "QR-код ещё не задан. Сгенерировать его из ссылки?\n"
                            "Напишите «да» для генерации или «нет» для пропуска.",
                            keyboard=admin_main_kb(),
                        )
                    else:
                        admin_awaiting.pop(user_id, None)
                        await message.answer("✅ VPN ссылка установлена.", keyboard=conn_actions_kb(kid, "vpn"))
                        if key["user_id"]:
                            from handlers.admin import _notify_connection_update
                            await _notify_connection_update(bot, key["user_id"], "VPN")
                    return

                # Ввод ссылки обхода БС через меню
                elif state.startswith("menu_set_bs_url:"):
                    kid = int(state.split(":")[1])
                    key = await get_key_by_id(kid)
                    if not key:
                        admin_awaiting.pop(user_id, None)
                        await message.answer("❌ Ключ не найден.", keyboard=admin_main_kb())
                        return
                    url = text_raw
                    await set_bs_url(kid, url)
                    conn = await get_connection_by_key(kid)
                    qr_path = conn.get("bs_qr_path") if conn else None
                    if not qr_path:
                        admin_awaiting[user_id] = f"gen_bs_qr:{kid}"
                        await message.answer(
                            "✅ Ссылка обхода блокировок установлена.\n\n"
                            "QR-код ещё не задан. Сгенерировать его из ссылки?\n"
                            "Напишите «да» для генерации или «нет» для пропуска.",
                            keyboard=admin_main_kb(),
                        )
                    else:
                        admin_awaiting.pop(user_id, None)
                        await message.answer("✅ Ссылка обхода блокировок установлена.", keyboard=conn_actions_kb(kid, "bs"))
                        if key["user_id"]:
                            from handlers.admin import _notify_connection_update
                            await _notify_connection_update(bot, key["user_id"], "Обход блокировок")
                    return

                # Ввод ссылки Hysteria v2 через меню
                elif state.startswith("menu_set_hyst_url:"):
                    kid = int(state.split(":")[1])
                    key = await get_key_by_id(kid)
                    if not key:
                        admin_awaiting.pop(user_id, None)
                        await message.answer("❌ Ключ не найден.", keyboard=admin_main_kb())
                        return
                    url = text_raw
                    await set_hyst_url(kid, url)
                    conn = await get_connection_by_key(kid)
                    qr_path = conn.get("hyst_qr_path") if conn else None
                    if not qr_path:
                        admin_awaiting[user_id] = f"gen_hyst_qr:{kid}"
                        await message.answer(
                            "✅ Ссылка Hysteria v2 установлена.\n\n"
                            "QR-код ещё не задан. Сгенерировать его из ссылки?\n"
                            "Напишите «да» для генерации или «нет» для пропуска.",
                            keyboard=admin_main_kb(),
                        )
                    else:
                        admin_awaiting.pop(user_id, None)
                        await message.answer("✅ Ссылка Hysteria v2 установлена.", keyboard=conn_actions_kb(kid, "hyst"))
                        if key["user_id"]:
                            from utils.notifications import notify_user
                            await notify_user(message.ctx_api, key["user_id"],
                                "🔔 Ваши данные подключения обновлены\n\nОбновлено: Hysteria v2\nНажмите «Мои подключения», чтобы получить актуальные данные.")
                    return

                # Ожидание фото QR для VPN через меню
                elif state.startswith("menu_upload_vpn_qr:"):
                    kid = int(state.split(":")[1])
                    photo_attachments = message.get_photo_attachments()
                    if not photo_attachments:
                        await message.answer("❌ Прикрепите изображение QR-кода к сообщению или нажмите «Отмена».", keyboard=conn_cancel_kb())
                        return
                    await _download_and_save_qr(message, photo_attachments, kid, "vpn")
                    admin_awaiting.pop(user_id, None)
                    return

                # Ожидание фото QR для обхода БС через меню
                elif state.startswith("menu_upload_bs_qr:"):
                    kid = int(state.split(":")[1])
                    photo_attachments = message.get_photo_attachments()
                    if not photo_attachments:
                        await message.answer("❌ Прикрепите изображение QR-кода к сообщению или нажмите «Отмена».", keyboard=conn_cancel_kb())
                        return
                    await _download_and_save_qr(message, photo_attachments, kid, "bs")
                    admin_awaiting.pop(user_id, None)
                    return

                # Ожидание фото QR для Hysteria v2 через меню
                elif state.startswith("menu_upload_hyst_qr:"):
                    kid = int(state.split(":")[1])
                    photo_attachments = message.get_photo_attachments()
                    if not photo_attachments:
                        await message.answer("❌ Прикрепите изображение QR-кода к сообщению или нажмите «Отмена».", keyboard=conn_cancel_kb())
                        return
                    await _download_and_save_qr(message, photo_attachments, kid, "hyst")
                    admin_awaiting.pop(user_id, None)
                    return

                # Генерация QR (подтверждение «да»/«нет»)
                elif state.startswith("gen_vpn_qr:"):
                    kid = int(state.split(":")[1])
                    if text == "да":
                        url = await get_vpn_url(kid)
                        if url:
                            qr_path = generate_qr(url, kid, "vpn")
                            await set_vpn_qr_path(kid, qr_path)
                            await message.answer("✅ QR-код для VPN сгенерирован.", keyboard=conn_actions_kb(kid, "vpn"))
                        else:
                            await message.answer("❌ VPN ссылка не найдена.", keyboard=admin_main_kb())
                    else:
                        await message.answer("⏭️ Генерация QR пропущена.", keyboard=conn_actions_kb(kid, "vpn"))
                    admin_awaiting.pop(user_id, None)
                    return

                elif state.startswith("gen_bs_qr:"):
                    kid = int(state.split(":")[1])
                    if text == "да":
                        url = await get_bs_url(kid)
                        if url:
                            qr_path = generate_qr(url, kid, "bs")
                            await set_bs_qr_path(kid, qr_path)
                            await message.answer("✅ QR-код для обхода блокировок сгенерирован.", keyboard=conn_actions_kb(kid, "bs"))
                        else:
                            await message.answer("❌ Ссылка обхода не найдена.", keyboard=admin_main_kb())
                    else:
                        await message.answer("⏭️ Генерация QR пропущена.", keyboard=conn_actions_kb(kid, "bs"))
                    admin_awaiting.pop(user_id, None)
                    return

                elif state.startswith("gen_hyst_qr:"):
                    kid = int(state.split(":")[1])
                    if text == "да":
                        url = await get_hyst_url(kid)
                        if url:
                            qr_path = generate_qr(url, kid, "hyst")
                            await set_hyst_qr_path(kid, qr_path)
                            await message.answer("✅ QR-код для Hysteria v2 сгенерирован.", keyboard=conn_actions_kb(kid, "hyst"))
                        else:
                            await message.answer("❌ Ссылка Hysteria v2 не найдена.", keyboard=admin_main_kb())
                    else:
                        await message.answer("⏭️ Генерация QR пропущена.", keyboard=conn_actions_kb(kid, "hyst"))
                    admin_awaiting.pop(user_id, None)
                    return

            # Админ без состояния — показываем админ-панель
            await message.answer("🛠 Админ-панель", keyboard=admin_main_kb())
            return

        # --- Обычный пользователь: активация ключа ---

        # Если пользователь уже авторизован — игнорируем произвольный текст
        key = await get_key_by_user(user_id)
        if key:
            return

        # Если пользователь ожидает ввода ключа
        if user_id in _awaiting_key:
            key_value = message.text.strip()
            found_key = await get_key_by_value(key_value)

            if not found_key:
                await message.answer("❌ Ключ не найден. Проверьте правильность ввода и попробуйте снова.")
                return

            if found_key["is_active"]:
                await message.answer("❌ Этот ключ уже активирован другим пользователем.")
                return

            existing_key = await get_key_by_user(user_id)
            if existing_key:
                _awaiting_key.discard(user_id)
                await message.answer("✅ Вы уже авторизованы.", keyboard=main_menu_kb())
                return

            await activate_key(found_key["id"], user_id)
            _awaiting_key.discard(user_id)
            await message.answer(
                "✅ Ключ активирован! Добро пожаловать.\n\n"
                "Используйте кнопки ниже для навигации.",
                keyboard=main_menu_kb(),
            )
        else:
            _awaiting_key.add(user_id)
            await message.answer(
                "🔑 Пожалуйста, введите ключ доступа для активации.",
                keyboard=empty_kb(),
            )


async def _download_and_save_qr(message: Message, photo_attachments, key_id: int, service: str):
    """Скачивает фото из сообщения и сохраняет как QR-код."""
    try:
        photo = photo_attachments[0]
        if photo.images:
            photo_url = photo.images[-1].url
        elif photo.sizes:
            max_size = max(photo.sizes, key=lambda s: (s.width or 0) * (s.height or 0))
            photo_url = max_size.url
        else:
            await message.answer("❌ Не удалось получить URL изображения.", keyboard=conn_actions_kb(key_id, service))
            return

        os.makedirs(MEDIA_PATH, exist_ok=True)
        filepath = os.path.join(MEDIA_PATH, f"key_{key_id}_{service}.png")

        import aiohttp
        async with aiohttp.ClientSession() as session:
            async with session.get(photo_url) as resp:
                if resp.status == 200:
                    with open(filepath, "wb") as f:
                        f.write(await resp.read())
                else:
                    await message.answer("❌ Не удалось скачать изображение.", keyboard=conn_actions_kb(key_id, service))
                    return

        if service == "vpn":
            await set_vpn_qr_path(key_id, filepath)
        elif service == "bs":
            await set_bs_qr_path(key_id, filepath)
        else:
            await set_hyst_qr_path(key_id, filepath)

        labels = {"vpn": "VPN", "bs": "Обход блокировок", "hyst": "Hysteria v2"}
        service_label = labels.get(service, service)
        await message.answer(f"✅ QR-код для {service_label} загружен.", keyboard=conn_actions_kb(key_id, service))

        key = await get_key_by_id(key_id)
        if key and key["user_id"]:
            from utils.notifications import notify_user
            await notify_user(
                message.ctx_api,
                key["user_id"],
                f"🔔 Ваши данные подключения обновлены\n\nОбновлено: {service_label}\nНажмите «Мои подключения», чтобы получить актуальные данные.",
            )

    except Exception:
        await message.answer("❌ Произошла ошибка при загрузке QR-кода.", keyboard=conn_actions_kb(key_id, service))


async def _send_vpn_info(message: Message, key_id: int):
    """Отправляет ссылку VPN пользователю."""
    url = await get_vpn_url(key_id)
    if url:
        await message.answer(f"🔗 VPN ссылка:\n{url}", keyboard=service_detail_kb("vpn"))
    else:
        await message.answer("❌ Данные подключения VPN пока не заданы.", keyboard=service_detail_kb("vpn"))


async def _send_vpn_qr(message: Message, key_id: int):
    """Отправляет QR-код VPN пользователю."""
    qr_path = await get_vpn_qr_path(key_id)
    if qr_path and os.path.isfile(qr_path):
        try:
            uploader = PhotoMessageUploader(message.ctx_api)
            attachment = await uploader.upload(file_source=qr_path, peer_id=message.peer_id)
            await message.answer(
                "📷 QR-код для VPN:",
                attachment=attachment,
                keyboard=service_detail_kb("vpn"),
            )
        except Exception:
            await message.answer(
                "❌ Не удалось отправить QR-код. Попробуйте позже.",
                keyboard=service_detail_kb("vpn"),
            )
    else:
        await message.answer("❌ QR-код для VPN пока не задан.", keyboard=service_detail_kb("vpn"))


async def _send_bs_info(message: Message, key_id: int):
    """Отправляет ссылку обхода блокировок пользователю."""
    url = await get_bs_url(key_id)
    if url:
        await message.answer(f"🔗 Ссылка обхода блокировок:\n{url}", keyboard=service_detail_kb("bs"))
    else:
        await message.answer("❌ Данные подключения обхода блокировок пока не заданы.", keyboard=service_detail_kb("bs"))


async def _send_bs_qr(message: Message, key_id: int):
    """Отправляет QR-код обхода блокировок пользователю."""
    qr_path = await get_bs_qr_path(key_id)
    if qr_path and os.path.isfile(qr_path):
        try:
            uploader = PhotoMessageUploader(message.ctx_api)
            attachment = await uploader.upload(file_source=qr_path, peer_id=message.peer_id)
            await message.answer(
                "📷 QR-код для обхода блокировок:",
                attachment=attachment,
                keyboard=service_detail_kb("bs"),
            )
        except Exception:
            await message.answer(
                "❌ Не удалось отправить QR-код. Попробуйте позже.",
                keyboard=service_detail_kb("bs"),
            )
    else:
        await message.answer("❌ QR-код для обхода блокировок пока не задан.", keyboard=service_detail_kb("bs"))


async def _send_hyst_info(message: Message, key_id: int):
    """Отправляет ссылку Hysteria v2 пользователю."""
    url = await get_hyst_url(key_id)
    if url:
        await message.answer(f"🔗 Ссылка Hysteria v2:\n{url}", keyboard=service_detail_kb("hyst"))
    else:
        await message.answer("❌ Данные подключения Hysteria v2 пока не заданы.", keyboard=service_detail_kb("hyst"))


async def _send_hyst_qr(message: Message, key_id: int):
    """Отправляет QR-код Hysteria v2 пользователю."""
    qr_path = await get_hyst_qr_path(key_id)
    if qr_path and os.path.isfile(qr_path):
        try:
            uploader = PhotoMessageUploader(message.ctx_api)
            attachment = await uploader.upload(file_source=qr_path, peer_id=message.peer_id)
            await message.answer(
                "📷 QR-код для Hysteria v2:",
                attachment=attachment,
                keyboard=service_detail_kb("hyst"),
            )
        except Exception:
            await message.answer(
                "❌ Не удалось отправить QR-код. Попробуйте позже.",
                keyboard=service_detail_kb("hyst"),
            )
    else:
        await message.answer("❌ QR-код для Hysteria v2 пока не задан.", keyboard=service_detail_kb("hyst"))
