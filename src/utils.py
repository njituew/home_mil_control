import logging

from aiogram import Bot
from aiogram.exceptions import TelegramAPIError
from aiogram.types import BotCommand, BotCommandScopeChat

from db.utils import get_admin_ids

module_logger = logging.getLogger(__name__)


async def set_commands(bot: Bot):
    user_commands = [
        BotCommand(command="ping", description="Понг"),
        BotCommand(command="info", description="Откуда ноги растут"),
    ]
    try:
        await bot.set_my_commands(user_commands)
    except TelegramAPIError as e:
        module_logger.error(f"Ошибка установки пользовательских команд: {e}")

    admin_commands = [
        BotCommand(command="users", description="Список пользователей"),
        BotCommand(
            command="user",
            description="Информация о пользователе по фамилии или Telegram ID",
        ),
        BotCommand(
            command="delete",
            description="Удалить пользователя: <telegram_id|фамилия>",
        ),
        BotCommand(
            command="control", description="Посмотреть текущие отметки геолокации"
        ),
        BotCommand(
            command="clear", description="Очистить отметки геолокации за сегодня"
        ),
        BotCommand(
            command="where_is",
            description="Посмотреть последнюю локацию пользователя: <telegram_id|фамилия>",
        ),
        BotCommand(
            command="add_alt",
            description="Добавить альтернативную локацию: <telegram_id|фамилия> <latitude> <longitude> [комментарий]",
        ),
        BotCommand(
            command="user_alt",
            description="Альтернативные локации пользователя: <telegram_id|фамилия>",
        ),
        BotCommand(command="all_alt", description="Все альтернативные локации"),
        BotCommand(
            command="del_alt", description="Удалить альтернативную локацию по ID"
        ),
        BotCommand(
            command="ping_all", description="Отправить сообщение всем пользователям"
        ),
        BotCommand(command="admins", description="Список администраторов"),
        BotCommand(
            command="add_admin",
            description="Добавить администратора: <telegram_id|фамилия> [алиас]",
        ),
        BotCommand(
            command="add_alias",
            description="Установить алиас администратора: <telegram_id|фамилия> <алиас>",
        ),
        BotCommand(
            command="remove_alias",
            description="Удалить алиас администратора: <telegram_id|фамилия>",
        ),
        BotCommand(
            command="delete_admin",
            description="Удалить администратора: <telegram_id|фамилия>",
        ),
        BotCommand(command="ping", description="Понг"),
        BotCommand(command="info", description="Откуда ноги растут"),
        BotCommand(
            command="change_home",
            description="Перевести пользователя в режим смены домашней локации: <telegram_id|фамилия>",
        ),
    ]
    try:
        admins = await get_admin_ids()
        for admin in admins:
            await bot.set_my_commands(
                admin_commands, scope=BotCommandScopeChat(chat_id=admin)
            )
    except TelegramAPIError as e:
        module_logger.error(f"Ошибка установки админских команд: {e}")
