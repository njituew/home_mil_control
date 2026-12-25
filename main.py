import asyncio
import logging

from src.bot import create_bot

module_logger = logging.getLogger(__name__)


async def main():
    bot, dp, scheduler = await create_bot()

    try:
        module_logger.info("Бот запускается...")
        await dp.start_polling(bot)
    finally:
        scheduler.shutdown()
        module_logger.info("Бот остановлен")


if __name__ == "__main__":
    asyncio.run(main())
