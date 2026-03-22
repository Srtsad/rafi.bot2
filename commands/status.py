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
# КОМАНДА МОЙ СТАТУС
# ==================================================
@router.message(lambda m: m.text and m.text.lower() == "мой статус")
async def my_status_cmd(message: types.Message):
    player = await get_player_db(message.from_user.id)

    if not player:
        await message.answer("❌ Игрок не найден.")
        return

    # Просто строка со статусом
    await message.answer(
        f"🏆 Ваш статус: {player.status}"
    )