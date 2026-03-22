from aiogram import Router, types
from utils.helpers import get_player, save_player, get_mention

router = Router()

# ===== Команда "Мой ник" =====
@router.message(lambda m: m.text and m.text.lower() in ["ник", "мой ник"])
async def my_nick(message: types.Message):
    user = message.from_user

    player = await get_player(
        user.id,
        user.first_name,
        f"@{user.username}" if user.username else None
    )

    display_name = player.nickname or "Игрок"
    mention = await get_mention(player.user_id)

    await message.answer(
        f'🗂 Ваш ник — «{display_name}»',
        parse_mode="HTML"
    )


# ===== Команда "Сменить ник" =====
@router.message(lambda m: m.text and m.text.lower().startswith("сменить ник"))
async def set_nick(message: types.Message):
    parts = message.text.split(maxsplit=2)

    if len(parts) < 3:
        await message.answer("💢 Используйте: Сменить ник [новый ник]")
        return

    new_nick = parts[2].strip()

    # Проверка минимальной длины
    if len(new_nick) < 5:
        await message.answer(f"❌ {new_nick}, ваш ник не может быть короче 5 символов 😞")
        return

    # Проверка максимальной длины
    if len(new_nick) > 17:
        await message.answer(f"❌ {new_nick}, ваш ник не может быть длиннее 17 символов 😞")
        return

    player = await get_player(
        message.from_user.id,
        message.from_user.first_name,
        f"@{message.from_user.username}" if message.from_user.username else None
    )

    player.nickname = new_nick
    await save_player(player)

    await message.answer(f"✅ Ваш ник изменён на «{new_nick}»")