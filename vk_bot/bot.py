"""Точка входа: инициализация и запуск бота."""
import logging
import sys
import os

from vkbottle import Bot

from config import BOT_TOKEN, ADMIN_IDS
from database.db import init_db
from handlers.user import register_user_handlers
from handlers.admin import register_admin_handlers

# Настраиваем логирование
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)

# Убеждаемся, что рабочая директория — папка vk_bot
WORK_DIR = os.path.dirname(os.path.abspath(__file__))
os.chdir(WORK_DIR)


async def _on_startup():
    """Задача инициализации при запуске бота."""
    await init_db()
    logger.info("База данных инициализирована.")


def main():
    if not BOT_TOKEN:
        logger.error("BOT_TOKEN не задан! Укажите его в файле .env")
        sys.exit(1)

    if not ADMIN_IDS:
        logger.warning("ADMIN_IDS не заданы! Административные команды будут недоступны.")

    # Создание бота
    bot = Bot(token=BOT_TOKEN)

    # Регистрация хендлеров: сначала админские (более специфичные),
    # потом пользовательские — чтобы админ-правила проверялись первыми
    register_admin_handlers(bot)
    register_user_handlers(bot)

    # Инициализация БД перед запуском polling
    # Вызов _on_startup() создаёт объект корутины, который loop_wrapper
    # выполнит через run_until_complete в начале run_forever
    bot.loop_wrapper.on_startup.append(_on_startup())

    # run_forever — синхронный метод: добавляет run_polling как задачу
    # в loop_wrapper и запускает event loop блокирующим вызовом
    bot.run_forever()


if __name__ == "__main__":
    main()
