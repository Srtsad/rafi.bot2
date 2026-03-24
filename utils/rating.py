# utils/rating.py
from sqlalchemy import select
from database.models import async_session, User, Business
import asyncio

# =========================
# НАСТРОЙКИ РЕЙТИНГА
# =========================
CAR_RATING = 100
BIZ_RATING = 300
OTHER_PROPERTY_RATING = 50  # рейтинг за прочее имущество

# =========================
# ИНИЦИАЛИЗАЦИЯ rating_history ДЛЯ СТАРЫХ ИГРОКОВ
# =========================
async def initialize_rating_history():
    """
    Заполняет rating_history для старых игроков.
    Каждый уникальный объект по типу и имени учитывается один раз.
    """
    async with async_session() as session:
        result = await session.execute(select(User))
        users = result.scalars().all()

        for user in users:
            accounted_items = set()

            # имущество
            if user.property:
                for item in user.property:
                    key = f"{item.get('type')}_{item.get('name')}"
                    accounted_items.add(key)

            # бизнесы
            biz_result = await session.execute(
                select(Business).where(Business.owner_id == user.user_id)
            )
            businesses = biz_result.scalars().all()
            for biz in businesses:
                accounted_items.add(biz.id)

            user.rating_history = list(accounted_items)

        await session.commit()
        print("✅ Инициализация rating_history завершена")

# =========================
# ПОДСЧЁТ РЕЙТИНГА С УНИКАЛЬНОСТЬЮ
# =========================
def calculate_rating(user: User, businesses: list[Business]) -> int:
    rating = 0
    accounted_items = set()  # уникальные объекты по типу/имени и бизнесы

    # имущество
    if user.property:
        for item in user.property:
            key = f"{item.get('type')}_{item.get('name')}"  # уникальный ключ
            if key in accounted_items:
                continue  # уже учитывали
            if item.get("type") == "car":
                rating += CAR_RATING
            else:
                rating += OTHER_PROPERTY_RATING
            accounted_items.add(key)

    # бизнесы
    if businesses:
        for biz in businesses:
            if biz.id in accounted_items:
                continue
            rating += BIZ_RATING
            accounted_items.add(biz.id)

    # сохраняем историю начисленных объектов
    user.rating_history = list(accounted_items)
    return rating

# =========================
# ОБНОВИТЬ ОДНОГО ИГРОКА
# =========================
async def update_user_rating(user_id: int):
    async with async_session() as session:
        result = await session.execute(select(User).where(User.user_id == user_id))
        user = result.scalar_one_or_none()
        if not user:
            return

        biz_result = await session.execute(
            select(Business).where(Business.owner_id == user_id)
        )
        businesses = biz_result.scalars().all()

        user.rating = calculate_rating(user, businesses)
        await session.commit()

# =========================
# ОБНОВИТЬ ВСЕХ ИГРОКОВ
# =========================
async def update_all_ratings():
    async with async_session() as session:
        result = await session.execute(select(User))
        users = result.scalars().all()

        for user in users:
            biz_result = await session.execute(
                select(Business).where(Business.owner_id == user.user_id)
            )
            businesses = biz_result.scalars().all()

            user.rating = calculate_rating(user, businesses)

        await session.commit()
        print("🔄 Все рейтинги пересчитаны с учётом уникальности")

# =========================
# ФОНОВЫЙ ВОРКЕР
# =========================
async def rating_background_worker():
    while True:
        try:
            await update_all_ratings()
        except Exception as e:
            print(f"❌ Ошибка рейтинга: {e}")
        await asyncio.sleep(60)  # каждые 60 секунд

# =========================
# ПРИМЕР ИСПОЛЬЗОВАНИЯ
# =========================
# await initialize_rating_history()  # выполнить один раз для старых игроков
# await update_user_rating(user_id)  # после покупки нового предмета/бизнеса
# asyncio.create_task(rating_background_worker())  # запуск фона
