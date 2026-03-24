from sqlalchemy import select
from database.models import async_session, User, Business

# =========================
# НАСТРОЙКИ РЕЙТИНГА
# =========================
CAR_RATING = 100
BIZ_RATING = 300
OTHER_PROPERTY_RATING = 50  # рейтинг за прочее имущество

# =========================
# ПОДСЧЁТ РЕЙТИНГА
# =========================
def calculate_rating(user: User, businesses: list[Business]) -> int:
    rating = 0

    # ИМУЩЕСТВО
    if user.property:
        for item in user.property:
            typ = item.get("type", "other")
            if typ == "car":
                rating += CAR_RATING
            else:
                rating += OTHER_PROPERTY_RATING

    # БИЗНЕСЫ
    if businesses:
        for biz in businesses:
            rating += BIZ_RATING

    return rating

# =========================
# ОБНОВИТЬ ОДНОГО ИГРОКА
# =========================
async def update_user_rating(user_id: int):
    async with async_session() as session:
        result = await session.execute(
            select(User).where(User.user_id == user_id)
        )
        user = result.scalar_one_or_none()

        if not user:
            return

        # Получаем бизнесы
        biz_result = await session.execute(
            select(Business).where(Business.owner_id == user_id)
        )
        businesses = biz_result.scalars().all()

        # Обновляем рейтинг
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

# =========================
# ФОНОВЫЙ ВОРКЕР (можно оставить для подстраховки)
# =========================
import asyncio

async def rating_background_worker():
    while True:
        try:
            await update_all_ratings()
            print("🔄 Рейтинг обновлён (фоново)")
        except Exception as e:
            print(f"❌ Ошибка рейтинга: {e}")

        await asyncio.sleep(60)  # раз в минуту

# =========================
# ФУНКЦИЯ ДЛЯ ВЫЗОВА ПО МОМЕНТУ ИЗМЕНЕНИЯ
# =========================
# Когда добавляешь/удаляешь имущество или бизнес, вызывай:
# await update_user_rating(user_id)
# Это будет мгновенно пересчитывать рейтинг