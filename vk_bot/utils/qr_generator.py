"""Генерация QR-кодов из ссылок."""
import os
import qrcode
from config import MEDIA_PATH


def generate_qr(url: str, key_id: int, service: str) -> str:
    """
    Генерирует QR-код из URL и сохраняет как PNG.
    
    :param url: Ссылка для кодирования
    :param key_id: ID ключа (для имени файла)
    :param service: Тип сервиса ('vpn' или 'bs')
    :return: Путь к сохранённому файлу
    """
    os.makedirs(MEDIA_PATH, exist_ok=True)

    filename = f"key_{key_id}_{service}.png"
    filepath = os.path.join(MEDIA_PATH, filename)

    img = qrcode.make(url)
    img.save(filepath)

    return filepath
