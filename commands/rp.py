from aiogram import Router, types
from database.models import User
from database.db import async_session

router = Router()

# ===== РП действия =====
RP_ACTIONS = {
    "дать пять": "дал(-а) пять",
    "испугать": "испугал(-а)",
    "извиниться": "извинился(-ась) перед",
    "кусь": "сделал(-а) кусь",
    "обнять": "обнял(-а)",
    "поздравить": "поздравил(-а)",
    "поцеловать": "поцеловал(-а)",
    "прижать": "прижал(-а)",
    "пожать руку": "пожал(-а) руку",
    "похвалить": "похвалил(-а)",
    "погладить": "погладил(-а)",
    "дать по лбу": "дал(-а) по лбу",
    "пнуть": "пнул(-а)",
    "покормить": "покормил(-а)",
    "ущипнуть": "ущипнул(-а)",
    "ударить": "ударил(-а)",
    "укусить": "укусил(-а)",
    "шлепнуть": "шлепнул(-а)",
    "убить": "убил(-а)",
    "казнить": "казнил(-а)",
    "воскресить": "воскресил(-а)",
    "изыди": "изгнал(-а)",
    "фейерверк": "запустил(-а) фейерверк с",
    "санки": "катался(-ась) на санках с",
    "сугроб": "нырнул(-а) в сугроб вместе с",
}

# ----------------------
# Список команд РП
# ----------------------
@router.message(lambda m: m.text and m.text.lower() in ["рп", "рп команды"])
async def rp_list(message: types.Message):
    text = "🎭 <b>РП команды</b>\n\n"
    text += "Использование:\n"
    text += "• ответом на сообщение\n"
    text += "• или: <code>действие @username</code>\n\n"
    text += "🗂 <b>Доступные действия:</b>\n"

    for i, cmd in enumerate(RP_ACTIONS.keys(), 1):
        text += f"{i}) {cmd}\n"

    await message.answer(text, parse_mode="HTML")


# ----------------------
# Получение или создание игрока (async)
# ----------------------
async def get_or_create_user(user):
    async with async_session() as session:
        result = await session.execute(
            User.__table__.select().where(User.user_id == user.id)
        )
        player = result.fetchone()
        if not player:
            player = User(
                user_id=user.id,
                username=user.first_name,
                tg_username=user.username or ""
            )
            session.add(player)
            await session.commit()
            await session.refresh(player)
        return player


# ----------------------
# Поиск игрока по нику / username / tg_username
# ----------------------
async def find_player_by_name(name: str):
    async with async_session() as session:
        name = name.lower().lstrip("@").strip()
        result = await session.execute(
            User.__table__.select().where(
                (User.nickname.ilike(name)) |
                (User.username.ilike(name)) |
                (User.tg_username.ilike(f"@{name}"))
            )
        )
        player = result.fetchone()
        return player


# ----------------------
# Обработчик РП
# ----------------------
@router.message(lambda m: m.text and m.text.lower().split()[0] in RP_ACTIONS)
async def rp_action(message: types.Message):
    action_key = message.text.lower().split()[0]
    action_text = RP_ACTIONS[action_key]

    from_player = await get_or_create_user(message.from_user)
    from_name = from_player.nickname or from_player.username or message.from_user.first_name
    from_mention = f'<a href="tg://user?id={message.from_user.id}">{from_name}</a>'

    target_player = None
    target_user_id = None

    # ===== ответом на сообщение =====
    if message.reply_to_message:
        reply_user = message.reply_to_message.from_user
        target_player = await get_or_create_user(reply_user)
        target_user_id = reply_user.id
    # ===== через @username или ник =====
    else:
        parts = message.text.split(maxsplit=1)
        if len(parts) >= 2:
            target_player = await find_player_by_name(parts[1])
            target_user_id = target_player.user_id if target_player else None

    if not target_player:
        await message.answer("❌ Укажите цель: ответом или @username/ник из базы")
        return

    target_name = target_player.nickname or target_player.username or "Игрок"
    target_mention = f'<a href="tg://user?id={target_user_id}">{target_name}</a>'

    text = f"{from_mention} {action_text} {target_mention}"
    await message.answer(text, parse_mode="HTML")