# commands/rating.py
from aiogram import Router, types
from sqlalchemy import select
from database.models import User, async_session

router = Router()

# ==================================================
# ПОЛУЧЕНИЕ ИГРОКА
# ==================================================
async def get_player_db(user_id: int):
    async with async_session() as session:
        result = await session.execute(
            select(User).where(User.user_id == user_id)
        )
        return result.scalar_one_or_none()

# ==================================================
# КОМАНДА РЕЙТИНГ
# ==================================================
@router.message(lambda m: m.text and m.text.lower() == "рейтинг")
async def rating_cmd(message: types.Message):
    player = await get_player_db(message.from_user.id)

    if not player:
        await message.answer("❌ Игрок не найден.")
        return

    # Отправляем только строку с рейтингом
    await message.answer(f"👑 Ваш рейтинг: {player.rating}")