import random
from datetime import datetime
from aiogram import Router, types, F
from database.models import async_session, User, get_or_create_user
from utils import emoji

gym_router = Router()
GYM_COOLDOWN = 1800  # 30 минут

# ==================================================
# СПОРТЗАЛ
# ==================================================
@gym_router.message(F.text.lower() == "спортзал")
async def gym_command(message: types.Message):
    # Получаем или создаем пользователя
    user = await get_or_create_user(
        user_id=message.from_user.id,
        nickname=message.from_user.full_name,
        tg_username=message.from_user.username
    )

    now = datetime.utcnow()

    # Проверка кулдауна
    if user.last_gym:
        elapsed = (now - user.last_gym).total_seconds()
        if elapsed < GYM_COOLDOWN:
            remaining = GYM_COOLDOWN - elapsed
            minutes = int(remaining // 60)
            seconds = int(remaining % 60)
            await message.answer(f"{emoji.ty13} Подожди {minutes} мин {seconds} сек.")
            return

    # Начисляем силу
    gained_strength = random.randint(1, 5)
    if user.exp is None:
        user.exp = 1
    user.exp += gained_strength
    user.strength = user.exp

    user.last_gym = now

    # Сохраняем изменения в БД
    async with async_session() as session:
        async with session.begin():
            session.add(user)

    await message.answer(
        f"{emoji.ty12} Ты потренировался в спортзале!\n"
        f"Сила +{gained_strength}\n"
        f"Текущая сила: {user.exp}"
    )

# ==================================================
# КОМАНДА МОЯ СИЛА
# ==================================================
@gym_router.message(F.text.lower() == "моя сила")
async def my_strength_command(message: types.Message):
    user = await get_or_create_user(
        user_id=message.from_user.id,
        nickname=message.from_user.full_name,
        tg_username=message.from_user.username
    )

    # Если вдруг поле пустое
    if user.exp is None:
        user.exp = 1
        user.strength = 1

    # Определяем отображаемое имя
    display_name = user.nickname or "Игрок"

    await message.answer(
        f"{emoji.ty12} <a href='tg://user?id={user.user_id}'>{display_name}</a>, "
        f"твоя сила: <b>{user.exp}</b>",
        parse_mode="HTML"
    )
