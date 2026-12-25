import logging

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import Message

from db.utils import (
    add_user,
    clean_surname,
    is_surname_taken,
    is_user_registered,
)

module_logger = logging.getLogger(__name__)

router = Router()


# стейты регистрации
class RegisterStates(StatesGroup):
    waiting_for_surname = State()
    waiting_for_location = State()


@router.message(Command("start"))
async def cmd_start(message: Message, state: FSMContext):
    # проверка регистрации пользователя
    if await is_user_registered(message.from_user.id):
        await message.answer("Вы уже зарегистрированы!")
        await state.clear()
        return
    # начало регистрации
    await message.answer("Введите вашу фамилию.")
    await state.set_state(RegisterStates.waiting_for_surname)


@router.message(RegisterStates.waiting_for_surname)
async def process_surname(message: Message, state: FSMContext):
    surname = clean_surname(message.text)
    if not surname:
        await message.answer("Введите вашу фамилию текстом.")
        return
    if await is_surname_taken(surname):
        await message.answer(
            f"Фамилия '{surname}' уже занята.\n"
            "Добавьте первую букву имени с точкой, например: Иванов А."
        )
        return
    await state.update_data(surname=surname)
    await message.answer(
        "Теперь отправьте вашу домашнюю геолокацию (гео-метку телеграма по кнопке 'Транслировать местоположение' или выберите точку на карте)."
    )
    await state.set_state(RegisterStates.waiting_for_location)


@router.message(RegisterStates.waiting_for_location, F.location)
async def process_location(message: Message, state: FSMContext):
    user_data = await state.get_data()
    surname = user_data.get("surname")
    if not surname:
        await message.answer("Введите вашу фамилию.")
        await state.set_state(RegisterStates.waiting_for_surname)
        return
    # Повторяем проверку при сохранении: пока пользователь отправлял геолокацию,
    # фамилию мог успеть занять кто-то другой.
    if not await add_user(
        message.from_user.id,
        surname,
        message.location.latitude,
        message.location.longitude,
    ):
        await message.answer(
            f"Фамилия '{surname}' уже занята.\n"
            "Добавьте первую букву имени с точкой, например: Иванов А."
        )
        await state.set_state(RegisterStates.waiting_for_surname)
        return
    await message.answer("Регистрация завершена.")
    module_logger.info(
        f"Зарегистрирован новый пользователь: "
        f"{message.from_user.id}, "
        f"{user_data['surname']}, "
        f"{message.location.latitude}, "
        f"{message.location.longitude}"
    )
    await state.clear()


@router.message(RegisterStates.waiting_for_location)
async def invalid_location(message: Message):
    await message.answer("Отправьте геолокацию.")


def register_registration_handlers(dp):
    dp.include_router(router)
