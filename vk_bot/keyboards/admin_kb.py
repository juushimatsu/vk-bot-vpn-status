"""Клавиатуры для администратора."""
from vkbottle import Keyboard, KeyboardButtonColor, Text


def admin_main_kb() -> str:
    """Главное меню администратора."""
    kb = Keyboard()
    kb.add(Text("🔑 Управление ключами", payload={"action": "admin_keys"}), color=KeyboardButtonColor.PRIMARY)
    kb.row()
    kb.add(Text("📡 Данные подключений", payload={"action": "admin_connections"}), color=KeyboardButtonColor.PRIMARY)
    kb.row()
    kb.add(Text("📊 Статусы", payload={"action": "admin_statuses"}), color=KeyboardButtonColor.PRIMARY)
    kb.row()
    kb.add(Text("← Пользовательское меню", payload={"action": "back_user_menu"}), color=KeyboardButtonColor.SECONDARY)
    return kb.get_json()


def admin_keys_kb() -> str:
    """Меню управления ключами."""
    kb = Keyboard()
    kb.add(Text("➕ Создать ключ", payload={"action": "admin_addkey"}), color=KeyboardButtonColor.POSITIVE)
    kb.row()
    kb.add(Text("📋 Список ключей", payload={"action": "admin_listkeys"}), color=KeyboardButtonColor.SECONDARY)
    kb.row()
    kb.add(Text("← Назад", payload={"action": "back_admin_main"}), color=KeyboardButtonColor.SECONDARY)
    return kb.get_json()


def key_list_kb(keys: list[dict], page: int = 1, per_page: int = 4) -> str:
    """Список ключей с кнопками действий (управление ключами)."""
    total_pages = max(1, (len(keys) + per_page - 1) // per_page)
    page = max(1, min(page, total_pages))
    start = (page - 1) * per_page
    page_keys = keys[start:start + per_page]

    kb = Keyboard()
    for i, k in enumerate(page_keys):
        status = "✅" if k["is_active"] else "⏳"
        label = f"{status} #{k['id']} {k['name']}"
        if len(label) > 40:
            label = label[:37] + "..."
        kb.add(Text(label, payload={"action": "key_detail", "key_id": k["id"]}), color=KeyboardButtonColor.PRIMARY)
        if i < len(page_keys) - 1:
            kb.row()

    # Навигация
    kb.row()
    if page > 1:
        kb.add(Text("◀", payload={"action": "key_list_page", "page": page - 1}), color=KeyboardButtonColor.SECONDARY)
    kb.add(Text(f"{page}/{total_pages}", payload={"action": "noop"}), color=KeyboardButtonColor.SECONDARY)
    if page < total_pages:
        kb.add(Text("▶", payload={"action": "key_list_page", "page": page + 1}), color=KeyboardButtonColor.SECONDARY)

    kb.row()
    kb.add(Text("← Назад", payload={"action": "admin_keys"}), color=KeyboardButtonColor.SECONDARY)
    return kb.get_json()


def key_detail_kb(key_id: int, is_active: bool, has_user: bool) -> str:
    """Детальная информация о ключе с кнопками действий."""
    kb = Keyboard()
    if is_active and has_user:
        kb.add(Text("⛔ Отозвать доступ", payload={"action": "key_revoke", "key_id": key_id}), color=KeyboardButtonColor.NEGATIVE)
        kb.row()
    kb.add(Text("🗑 Удалить ключ", payload={"action": "key_delete", "key_id": key_id}), color=KeyboardButtonColor.NEGATIVE)
    kb.row()
    kb.add(Text("← К списку", payload={"action": "admin_listkeys"}), color=KeyboardButtonColor.SECONDARY)
    return kb.get_json()


def admin_statuses_kb() -> str:
    """Меню управления статусами."""
    kb = Keyboard()
    kb.add(Text("Статус VPN →", payload={"action": "admin_status_vpn"}), color=KeyboardButtonColor.PRIMARY)
    kb.add(Text("Статус Обхода БС →", payload={"action": "admin_status_bs"}), color=KeyboardButtonColor.PRIMARY)
    kb.row()
    kb.add(Text("Статус Hysteria v2 →", payload={"action": "admin_status_hyst"}), color=KeyboardButtonColor.PRIMARY)
    kb.row()
    kb.add(Text("← Назад", payload={"action": "back_admin_main"}), color=KeyboardButtonColor.SECONDARY)
    return kb.get_json()


def status_select_kb(service: str) -> str:
    """Клавиатура выбора статуса (3 варианта)."""
    kb = Keyboard()
    kb.add(Text("✅ Работает", payload={"action": f"set_{service}_working"}), color=KeyboardButtonColor.POSITIVE)
    kb.row()
    kb.add(Text("❌ Не работает", payload={"action": f"set_{service}_not_working"}), color=KeyboardButtonColor.NEGATIVE)
    kb.row()
    kb.add(Text("⚠️ Уточняется", payload={"action": f"set_{service}_unknown"}), color=KeyboardButtonColor.SECONDARY)
    kb.row()
    kb.add(Text("← Назад", payload={"action": "back_admin_statuses"}), color=KeyboardButtonColor.SECONDARY)
    return kb.get_json()


def conn_key_list_kb(keys: list[dict], page: int = 1, per_page: int = 4) -> str:
    """Список ключей для выбора (меню подключений)."""
    total_pages = max(1, (len(keys) + per_page - 1) // per_page)
    page = max(1, min(page, total_pages))
    start = (page - 1) * per_page
    page_keys = keys[start:start + per_page]

    kb = Keyboard()
    for i, k in enumerate(page_keys):
        status = "✅" if k["is_active"] else "⏳"
        label = f"{status} #{k['id']} {k['name']}"
        # VK ограничивает длину текста кнопки ~40 символов
        if len(label) > 40:
            label = label[:37] + "..."
        kb.add(Text(label, payload={"action": "conn_select_key", "key_id": k["id"]}), color=KeyboardButtonColor.PRIMARY)
        if i < len(page_keys) - 1:
            kb.row()

    # Навигация
    kb.row()
    if page > 1:
        kb.add(Text("◀", payload={"action": "conn_keys_page", "page": page - 1}), color=KeyboardButtonColor.SECONDARY)
    kb.add(Text(f"{page}/{total_pages}", payload={"action": "noop"}), color=KeyboardButtonColor.SECONDARY)
    if page < total_pages:
        kb.add(Text("▶", payload={"action": "conn_keys_page", "page": page + 1}), color=KeyboardButtonColor.SECONDARY)

    kb.row()
    kb.add(Text("← Назад", payload={"action": "back_admin_main"}), color=KeyboardButtonColor.SECONDARY)
    return kb.get_json()


def conn_service_kb(key_id: int) -> str:
    """Выбор сервиса для конкретного ключа."""
    kb = Keyboard()
    kb.add(Text("VPN", payload={"action": "conn_vpn", "key_id": key_id}), color=KeyboardButtonColor.POSITIVE)
    kb.add(Text("Обход блокировок", payload={"action": "conn_bs", "key_id": key_id}), color=KeyboardButtonColor.POSITIVE)
    kb.row()
    kb.add(Text("Hysteria v2", payload={"action": "conn_hyst", "key_id": key_id}), color=KeyboardButtonColor.POSITIVE)
    kb.row()
    kb.add(Text("← К списку ключей", payload={"action": "admin_connections"}), color=KeyboardButtonColor.SECONDARY)
    return kb.get_json()


def conn_actions_kb(key_id: int, service: str) -> str:
    """Действия с подключением: задать ссылку, загрузить QR, сгенерировать QR."""
    labels = {"vpn": "VPN", "bs": "Обход БС", "hyst": "Hysteria v2"}
    service_label = labels.get(service, service)
    kb = Keyboard()
    kb.add(Text(f"🔗 Задать ссылку {service_label}", payload={"action": f"conn_set_url_{service}", "key_id": key_id}), color=KeyboardButtonColor.PRIMARY)
    kb.row()
    kb.add(Text(f"📷 Загрузить QR {service_label}", payload={"action": f"conn_upload_qr_{service}", "key_id": key_id}), color=KeyboardButtonColor.PRIMARY)
    kb.add(Text(f"🖼 Сгенерировать QR {service_label}", payload={"action": f"conn_gen_qr_{service}", "key_id": key_id}), color=KeyboardButtonColor.SECONDARY)
    kb.row()
    kb.add(Text("← Назад к сервису", payload={"action": "conn_back_service", "key_id": key_id}), color=KeyboardButtonColor.SECONDARY)
    return kb.get_json()


def conn_cancel_kb() -> str:
    """Клавиатура с кнопкой отмены (при ожидании ввода URL/QR)."""
    kb = Keyboard()
    kb.add(Text("← Отмена", payload={"action": "conn_cancel"}), color=KeyboardButtonColor.NEGATIVE)
    return kb.get_json()
