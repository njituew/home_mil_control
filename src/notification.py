import logging

from aiogram import Bot
from aiogram.exceptions import TelegramAPIError

from db.utils import get_admin_ids, get_all_controls, get_all_users
from src.reports import generate_report

module_logger = logging.getLogger(__name__)


async def send_reminder(bot: Bot):
    module_logger.info("Рассылка напоминаний пользователям")
    users = await get_all_users()
    for user in users:
        try:
            await bot.send_message(
                user.telegram_id, "🚨 Отправьте свою геолокацию до 22:10."
            )
        except TelegramAPIError as e:
            module_logger.error(f"Ошибка отправки пользователю {user.telegram_id}: {e}")


async def send_last_chance(bot: Bot):
    module_logger.info("Отправка последнего предупреждения пользователям")

    users = await get_all_users()
    controls = await get_all_controls()

    not_checked = [
        user
        for user in users
        if user.telegram_id not in {c.telegram_id for c in controls}
    ]

    for user in not_checked:
        try:
            await bot.send_message(
                user.telegram_id, "🚨 Осталось 5 минут чтобы отправить свою локацию."
            )
        except TelegramAPIError as e:
            module_logger.error(f"Ошибка отправки пользователю {user.telegram_id}: {e}")


async def send_daily_report(bot: Bot):
    module_logger.info("Рассылка ежедневного отчёта администраторам")

    admins = await get_admin_ids()
    report = await generate_report()

    for admin_id in admins:
        try:
            await bot.send_message(admin_id, report)
        except TelegramAPIError as e:
            module_logger.error(f"Ошибка отправки админу {admin_id}: {e}")
