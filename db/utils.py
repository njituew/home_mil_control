import logging

from sqlalchemy import delete, select

from db.database import AsyncSessionLocal
from db.models import Admin, AlternativeLocation, TodayControl, User

module_logger = logging.getLogger(__name__)


# Users
async def is_user_registered(telegram_id: int) -> bool:
    async with AsyncSessionLocal() as session:
        result = await session.execute(
            select(User).where(User.telegram_id == telegram_id)
        )
        return result.scalar_one_or_none() is not None


async def is_surname_taken(surname: str) -> bool:
    async with AsyncSessionLocal() as session:
        result = await session.execute(select(User).where(User.surname == surname))
        return result.scalar_one_or_none() is not None


async def get_user_by_telegram_id(telegram_id: int):
    async with AsyncSessionLocal() as session:
        result = await session.execute(
            select(User).where(User.telegram_id == telegram_id)
        )
        return result.scalar_one_or_none()


async def get_user_by_surname(surname: str):
    async with AsyncSessionLocal() as session:
        result = await session.execute(select(User).where(User.surname == surname))
        return result.scalar_one_or_none()


async def get_users_by_surname(surname: str):
    async with AsyncSessionLocal() as session:
        result = await session.execute(select(User).where(User.surname == surname))
        return result.scalars().all()


async def add_user(telegram_id: int, surname: str, latitude: float, longitude: float):
    async with AsyncSessionLocal() as session:
        user = User(
            telegram_id=telegram_id,
            surname=surname,
            home_latitude=latitude,
            home_longitude=longitude,
        )
        session.add(user)
        await session.commit()


async def get_all_users():
    async with AsyncSessionLocal() as session:
        result = await session.execute(select(User))
        return result.scalars().all()


async def delete_user_by_telegram_id(telegram_id: int):
    async with AsyncSessionLocal() as session:
        await session.execute(delete(User).where(User.telegram_id == telegram_id))
        await session.commit()


# Admins
async def is_admin(telegram_id: int) -> bool:
    async with AsyncSessionLocal() as session:
        result = await session.execute(
            select(Admin).where(Admin.telegram_id == telegram_id)
        )
        return result.scalar_one_or_none() is not None


async def add_admin(telegram_id: int, alias: str | None = None):
    async with AsyncSessionLocal() as session:
        admin = Admin(telegram_id=telegram_id, alias=alias)
        session.add(admin)
        await session.commit()


async def get_admin_by_telegram_id(telegram_id: int):
    async with AsyncSessionLocal() as session:
        result = await session.execute(
            select(Admin).where(Admin.telegram_id == telegram_id)
        )
        return result.scalar_one_or_none()


async def set_admin_alias(telegram_id: int, alias: str | None) -> bool:
    """Set or clear an admin's alias. Returns False if the admin does not exist."""
    async with AsyncSessionLocal() as session:
        result = await session.execute(
            select(Admin).where(Admin.telegram_id == telegram_id)
        )
        admin = result.scalar_one_or_none()
        if not admin:
            return False
        admin.alias = alias
        await session.commit()
        return True


async def get_admin_ids() -> list[int]:
    async with AsyncSessionLocal() as session:
        result = await session.execute(select(Admin))
        admins = result.scalars().all()
        return [admin.telegram_id for admin in admins]


async def get_all_admins():
    async with AsyncSessionLocal() as session:
        result = await session.execute(select(Admin))
        return result.scalars().all()


async def delete_admin_by_telegram_id(telegram_id: int):
    async with AsyncSessionLocal() as session:
        await session.execute(delete(Admin).where(Admin.telegram_id == telegram_id))
        await session.commit()


async def clear_admins() -> int:
    """Delete all admins in a single query and return the number of deleted rows."""
    async with AsyncSessionLocal() as session:
        result = await session.execute(delete(Admin))
        await session.commit()
        return result.rowcount


# TodayControl
async def add_today_control(telegram_id: int, latitude: float, longitude: float):
    async with AsyncSessionLocal() as session:
        control = TodayControl(
            telegram_id=telegram_id,
            latitude=latitude,
            longitude=longitude,
        )
        session.add(control)
        await session.commit()


async def get_all_controls():
    async with AsyncSessionLocal() as session:
        result = await session.execute(select(TodayControl))
        return result.scalars().all()


async def get_today_control_by_id(telegram_id: int):
    async with AsyncSessionLocal() as session:
        result = await session.execute(
            select(TodayControl).where(TodayControl.telegram_id == telegram_id)
        )
        return result.scalar_one_or_none()


async def clear_today_control():
    async with AsyncSessionLocal() as session:
        await session.execute(delete(TodayControl))
        await session.commit()
        module_logger.info("Таблица TodayControl очищена.")


# AlternativeLocation
async def add_alternative_location(
    telegram_id: int, latitude: float, longitude: float, comment: str = None
):
    """
    Добавляет альтернативную локацию пользователю.
    """
    async with AsyncSessionLocal() as session:
        location = AlternativeLocation(
            telegram_id=telegram_id,
            latitude=latitude,
            longitude=longitude,
            comment=comment,
        )
        session.add(location)
        await session.commit()


async def get_alternative_locations(telegram_id: int):
    """
    Получает все альтернативные локации конкретного пользователя.
    """
    async with AsyncSessionLocal() as session:
        result = await session.execute(
            select(AlternativeLocation).where(
                AlternativeLocation.telegram_id == telegram_id
            )
        )
        return result.scalars().all()


async def delete_alternative_location(location_id: int) -> bool:
    """
    Удаляет альтернативную локацию по её ID.
    Возвращает True если локация была найдена и удалена, False если не найдена.
    """
    async with AsyncSessionLocal() as session:
        result = await session.execute(
            select(AlternativeLocation).where(AlternativeLocation.id == location_id)
        )
        location = result.scalar_one_or_none()
        if location:
            await session.delete(location)
            await session.commit()
            return True
        return False


async def get_all_alternative_locations():
    """
    Возвращает все альтернативные локации в базе.
    """
    async with AsyncSessionLocal() as session:
        result = await session.execute(select(AlternativeLocation))
        return result.scalars().all()
