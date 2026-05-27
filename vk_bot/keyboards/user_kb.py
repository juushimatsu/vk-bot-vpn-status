"""Клавиатуры для обычных пользователей."""
from vkbottle import Keyboard, KeyboardButtonColor, Text


def main_menu_kb() -> str:
    """Главная клавиатура авторизованного пользователя."""
    kb = Keyboard()
    kb.add(Text("📡 Мои подключения"), color=KeyboardButtonColor.PRIMARY)
    kb.row()
    kb.add(Text("🔴 Статус сервисов"), color=KeyboardButtonColor.SECONDARY)
    return kb.get_json()


def connections_kb() -> str:
    """Клавиатура выбора сервиса."""
    kb = Keyboard()
    kb.add(Text("VPN", payload={"action": "vpn"}), color=KeyboardButtonColor.POSITIVE)
    kb.add(Text("Обход блокировок", payload={"action": "bs"}), color=KeyboardButtonColor.POSITIVE)
    kb.row()
    kb.add(Text("Hysteria v2", payload={"action": "hyst"}), color=KeyboardButtonColor.POSITIVE)
    kb.row()
    kb.add(Text("← Назад", payload={"action": "back_main"}), color=KeyboardButtonColor.SECONDARY)
    return kb.get_json()


def service_detail_kb(service: str) -> str:
    """Клавиатура выбора действия для конкретного сервиса (ссылка / QR)."""
    kb = Keyboard()
    kb.add(Text("🔗 Ссылка", payload={"action": f"{service}_link"}), color=KeyboardButtonColor.PRIMARY)
    kb.add(Text("📷 QR-код", payload={"action": f"{service}_qr"}), color=KeyboardButtonColor.PRIMARY)
    kb.row()
    kb.add(Text("← Назад", payload={"action": "back_connections"}), color=KeyboardButtonColor.SECONDARY)
    return kb.get_json()


def empty_kb() -> str:
    """Пустая клавиатура (скрыть кнопки)."""
    kb = Keyboard()
    return kb.get_json()
