import logging

from sqlalchemy import delete, select, text

from db.database import AsyncSessionLocal
from db.models import Admin, AlternativeLocation, TodayControl, User

module_logger = logging.getLogger(__name__)


def clean_surname(surname: str | None) -> str:
    """Normalize whitespace in a surname while preserving its original casing."""
    return " ".join((surname or "").replace("\u00a0", " ").split())


def normalize_surname(surname: str | None) -> str:
    """Case-insensitive key used when comparing surnames."""
    return clean_surname(surname).casefold()


# Users
async def is_user_registered(telegram_id: int) -> bool:
    async with AsyncSessionLocal() as session:
        result = await session.execute(
            select(User).where(User.telegram_id == telegram_id)
        )
        return result.scalar_one_or_none() is not None


async def is_surname_taken(surname: str) -> bool:
    normalized = normalize_surname(surname)
    if not normalized:
        return False
    async with AsyncSessionLocal() as session:
        result = await session.execute(select(User.surname))
        return any(
            normalize_surname(stored) == normalized for stored in result.scalars()
        )


async def get_user_by_telegram_id(telegram_id: int):
    async with AsyncSessionLocal() as session:
        result = await session.execute(
            select(User).where(User.telegram_id == telegram_id)
        )
        return result.scalar_one_or_none()


async def get_user_by_surname(surname: str):
    cleaned = clean_surname(surname)
    if not cleaned:
        return None
    users = await get_users_by_surname(cleaned)
    if not users:
        return None
    exact = [user for user in users if user.surname == cleaned]
    return exact[0] if exact else users[0]


async def get_users_by_surname(surname: str):
    normalized = normalize_surname(surname)
    if not normalized:
        return []
    async with AsyncSessionLocal() as session:
        result = await session.execute(select(User))
        users = result.scalars().all()
    return [user for user in users if normalize_surname(user.surname) == normalized]


async def add_user(
    telegram_id: int, surname: str, latitude: float, longitude: float
) -> bool:
    """Create a user unless the surname (normalized) is already taken.

    Returns True when the user was created and False when the surname is taken.
    """
    surname = clean_surname(surname)
    normalized = normalize_surname(surname)
    if not normalized:
        return False
    async with AsyncSessionLocal() as session:
        if session.get_bind().dialect.name == "sqlite":
            # Serialize writers so the uniqueness check and insert are atomic.
            await session.execute(text("BEGIN IMMEDIATE"))
        result = await session.execute(select(User.surname))
        if any(
            normalize_surname(stored) == normalized for stored in result.scalars()
        ):
            await session.rollback()
            return False
        user = User(
            telegram_id=telegram_id,
            surname=surname,
            home_latitude=latitude,
            home_longitude=longitude,
        )
        session.add(user)
        await session.commit()
        return True


async def update_user_home_location(
    telegram_id: int, latitude: float, longitude: float
) -> bool:
    """Update a user's home coordinates. Returns False if the user does not exist."""
    async with AsyncSessionLocal() as session:
        result = await session.execute(
            select(User).where(User.telegram_id == telegram_id)
        )
        user = result.scalar_one_or_none()
        if not user:
            return False
        user.home_latitude = latitude
        user.home_longitude = longitude
        await session.commit()
        return True


async def get_all_users():
    async with AsyncSessionLocal() as session:
        result = await session.execute(select(User))
        return result.scalars().all()


async def delete_user_by_telegram_id(telegram_id: int):
    """Delete a user together with all their related data and admin rights."""
    async with AsyncSessionLocal() as session:
        await session.execute(
            delete(AlternativeLocation).where(
                AlternativeLocation.telegram_id == telegram_id
            )
        )
        await session.execute(
            delete(TodayControl).where(TodayControl.telegram_id == telegram_id)
        )
        await session.execute(delete(Admin).where(Admin.telegram_id == telegram_id))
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
    telegram_id: int, latitude: float, longitude: float, comment: str | None = None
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
