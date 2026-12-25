import logging

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import Message
from sqlalchemy.exc import SQLAlchemyError

from db.utils import get_user_by_telegram_id, update_user_home_location

module_logger = logging.getLogger(__name__)

router = Router()


class UpdateHomeStates(StatesGroup):
    waiting_for_location = State()


@router.message(UpdateHomeStates.waiting_for_location, F.location)
async def process_new_home_location(message: Message, state: FSMContext):
    """Сохраняет новую домашнюю локацию и только после этого сбрасывает состояние."""
    user = await get_user_by_telegram_id(message.from_user.id)
    if not user:
        await message.answer("Сначала пройдите регистрацию.")
        return

    latitude = message.location.latitude
    longitude = message.location.longitude
    if not (-90 <= latitude <= 90 and -180 <= longitude <= 180):
        await message.answer("❌ Некорректные координаты. Отправьте геолокацию ещё раз.")
        return

    try:
        updated = await update_user_home_location(
            message.from_user.id, latitude, longitude
        )
    except SQLAlchemyError as e:
        module_logger.error(
            f"Ошибка обновления домашней локации пользователя "
            f"{user.surname} ({user.telegram_id}): {e}"
        )
        await message.answer(
            "❌ Не удалось сохранить домашнюю локацию. Попробуйте отправить её ещё раз."
        )
        return

    if not updated:
        await message.answer(
            "❌ Пользователь не найден в базе. Отправьте геолокацию ещё раз."
        )
        return

    module_logger.info(
        f"Пользователь {user.surname} ({user.telegram_id}) изменил домашнюю локацию: "
        f"({user.home_latitude}, {user.home_longitude}) -> ({latitude}, {longitude})."
    )
    await message.answer(f"✅ Домашняя локация обновлена: {latitude}, {longitude}")
    await state.clear()


@router.message(UpdateHomeStates.waiting_for_location)
async def waiting_for_home_location(message: Message):
    """Не даёт выйти из режима изменения без успешного сохранения локации."""
    await message.answer(
        "Отправьте новую домашнюю геолокацию, чтобы завершить изменение. "
        "Пока локация не сохранена, выйти из режима нельзя."
    )


def register_home_handlers(dp):
    dp.include_router(router)
