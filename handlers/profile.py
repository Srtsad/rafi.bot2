from aiogram import Router, types
from aiogram.types import CallbackQuery
from sqlalchemy import select
from database.models import User, async_session
from keyboards.profile_kb import profile_buttons, back_to_profile
import time
from utils import emoji
router = Router()

line = "- - - - - - - - - - - - - - - - - - - - - - - - - - - - - - "
# ==================================================
# ЗАЩИТА КНОПОК
# ==================================================
async def protect_owner(call: CallbackQuery) -> bool:
    try:
        owner_id = int(call.data.split(":")[1])
    except:
        await call.answer()
        return False

    if call.from_user.id != owner_id:
        await call.answer("⛓ Это не ваша кнопка.")
        return False
    return True


# ==================================================
# ФОРМАТ ЧИСЕЛ
# ==================================================
def fmt(n):
    return f"{int(n):,}".replace(",", ".")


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
# ОБНОВЛЕНИЕ ЭНЕРГИИ
# ==================================================
async def update_energy(player: User):

    ENERGY_MAX = 100
    ENERGY_TICK = 5
    ENERGY_INTERVAL = 600

    now = time.time()
    last_tick = player.last_energy_tick or now

    elapsed = now - last_tick
    ticks = int(elapsed // ENERGY_INTERVAL)

    if ticks > 0:

        player.energy = min(
            ENERGY_MAX,
            player.energy + ticks * ENERGY_TICK
        )

        player.last_energy_tick = last_tick + ticks * ENERGY_INTERVAL

        async with async_session() as session:
            session.add(player)
            await session.commit()

    return player.energy


# ==================================================
# ФОРМАТ ИМУЩЕСТВА
# ==================================================
def format_property(player: User):

    property_list = player.property or []

    if not property_list:
        return "🏡 У вас нет имущества."

    categories = {
        "Самолёты": [],
        "Машины": [],
        "Телефоны": [],
        "Яхты": [],
        "Вертолёты": [],
        "Дома": [],
        "Прочее": []
    }

    for item in property_list:

        typ = item.get("type", "other")
        emoji = item.get("emoji", "")
        name = item.get("name", "Неизвестно")
        price = fmt(item.get("price", 0))

        line = f"{emoji} {name} — куплено за {price}$"

        if typ == "plane":
            categories["Самолёты"].append(line)

        elif typ == "car":
            categories["Машины"].append(line)

        elif typ == "phone":
            categories["Телефоны"].append(line)

        elif typ == "yacht":
            categories["Яхты"].append(line)

        elif typ == "heli":
            categories["Вертолёты"].append(line)

        elif typ == "house":
            categories["Дома"].append(line)

        else:
            categories["Прочее"].append(line)

    lines = ["🏡 <b>Ваше имущество:</b>\n"]

    for cat, items in categories.items():

        if items:
            lines.append(f"📌 <b>{cat}</b>")

            for i, line in enumerate(items, 1):
                lines.append(f"{i}. {line}")

            lines.append("")

    return "\n".join(lines)


# ==================================================
# ПРОФИЛЬ
# ==================================================
@router.message(lambda m: m.text and m.text.lower() == "профиль")
async def profile_cmd(message: types.Message):

    user_id = message.from_user.id
    player = await get_player_db(user_id)

    if not player:
        await message.answer("❌ Игрок не найден.")
        return

    energy = await update_energy(player)

    display_name = (
        player.nickname
        or player.tg_username
        or message.from_user.first_name
    )

    mention = f'<a href="tg://user?id={user_id}">{display_name}</a>'

    clan_id = player.clan_id or "Нет"

    line = "- - - - - - - - - - - - - - - - - - - - - - - - - - - - - -"

    text = (
        f"<b>{mention}</b>, Ваш профиль:\n"
        f"{line}\n"
        f"├ {emoji.wee} <b>ID:</b> <a href='tg://user?id={user_id}'>{user_id}</a>\n"
        f"├ {emoji.stat} <b>Статус:</b> {player.status}\n"
        f"├ {emoji.mani} <b>Денег:</b> {fmt(player.money)}$\n"
        f"├ {emoji.bank} <b>В банке:</b> {fmt(player.bank)}$\n"
        f"├ {emoji.cart} <b>Бизнес счёт:</b> {fmt(player.biz_account)}$\n"
        f"├ {emoji.btc} <b>Биткоины:</b> {player.btc}\n"
        f"├ {emoji.eng} <b>Энергия:</b> {energy}\n"
        f"├ {emoji.reit} <b>Рейтинг:</b> {player.rating}\n"
        f"├ {emoji.clan} <b>ID клана:</b> {clan_id}\n"
        f"├ {emoji.sila} <b>Сила:</b> {player.exp}\n"
        f"├ {emoji.igre} <b>Всего игр:</b> {player.games_played}\n"
        f"{line}\n\n"
        f"<blockquote>{emoji.kaler} <b>Дата регистрации:</b> {player.registration_date}</blockquote>"
    )

    await message.answer(
        text,
        reply_markup=profile_buttons(user_id),
        parse_mode="HTML"
    )


# ==================================================
# НАЗАД В ПРОФИЛЬ
# ==================================================
@router.callback_query(lambda c: c.data.startswith("profile_back:"))
async def profile_back(call: CallbackQuery):

    if not await protect_owner(call):
        return

    user_id = call.from_user.id  # ✅ добавляем эту строку

    player = await get_player_db(user_id)

    if not player:
        await call.answer("❌ Игрок не найден.")
        return

    energy = await update_energy(player)

    display_name = player.nickname or player.tg_username or "Игрок"
    mention = f'<a href="tg://user?id={user_id}">{display_name}</a>'

    clan_id = player.clan_id or "Нет"

    text = (
        f"<b>{mention}</b>, Ваш профиль:\n"
        f"{line}\n"
        f"├ {emoji.wee} <b>ID:</b> <a href='tg://user?id={user_id}'>{user_id}</a>\n"
        f"├ {emoji.stat} <b>Статус:</b> {player.status}\n"
        f"├ {emoji.mani} <b>Денег:</b> {fmt(player.money)}$\n"
        f"├ {emoji.bank} <b>В банке:</b> {fmt(player.bank)}$\n"
        f"├ {emoji.cart} <b>Бизнес счёт:</b> {fmt(player.biz_account)}$\n"
        f"├ {emoji.btc} <b>Биткоины:</b> {player.btc}\n"
        f"├ {emoji.eng} <b>Энергия:</b> {energy}\n"
        f"├ {emoji.reit} <b>Рейтинг:</b> {player.rating}\n"
        f"├ {emoji.clan} <b>ID клана:</b> {clan_id}\n"
        f"├ {emoji.sila} <b>Сила:</b> {player.exp}\n"
        f"├ {emoji.igre} <b>Всего игр:</b> {player.games_played}\n"
        f"{line}\n\n"
        f"<blockquote>{emoji.kaler} <b>Дата регистрации:</b> {player.registration_date}</blockquote>"
    )

    await call.message.edit_text(
        text,
        reply_markup=profile_buttons(user_id),
        parse_mode="HTML"
    )

    await call.answer()

# ==================================================
# ИМУЩЕСТВО
# ==================================================
@router.callback_query(lambda c: c.data.startswith("profile_property:"))
async def profile_property(call: CallbackQuery):

    if not await protect_owner(call):
        return

    player = await get_player_db(call.from_user.id)

    text = format_property(player)

    await call.message.edit_text(
        text,
        reply_markup=back_to_profile(call.from_user.id),
        parse_mode="HTML"
    )

    await call.answer()


# ==================================================
# БИЗНЕС
# ==================================================
@router.callback_query(lambda c: c.data.startswith("profile_business:"))
async def profile_business(call: CallbackQuery):

    if not await protect_owner(call):
        return

    user_id = call.from_user.id
    async with async_session() as session:
        result = await session.execute(
            select(Business).where(Business.owner_id == user_id)
        )
        businesses = result.scalars().all()

    if businesses:
        text = "💼 <b>Ваш бизнес:</b>\n"
        for biz in businesses:
            text += f"\n🏢 {biz.type}"
    else:
        text = "💼 У вас нет бизнеса."

    await call.message.edit_text(
        text,
        reply_markup=back_to_profile(user_id),
        parse_mode="HTML"
    )

    await call.answer()


# ==================================================
# КОМАНДА ИМУЩЕСТВО
# ==================================================
@router.message(lambda m: m.text and m.text.lower() == "имущество")
async def property_cmd(message: types.Message):

    player = await get_player_db(message.from_user.id)

    text = format_property(player)

    await message.answer(
        text,
        reply_markup=back_to_profile(message.from_user.id),
        parse_mode="HTML"
    )


# ==================================================
# МОИ БИЗНЕСЫ
# ==================================================

from database.models import Business
from sqlalchemy import select


@router.message(lambda m: m.text and m.text.lower() in ["мои бизнесы", "бизнесы", "бизы"])
async def cmd_my_businesses(message: types.Message):

    user_id = message.from_user.id

    async with async_session() as session:

        result = await session.execute(
            select(Business).where(Business.owner_id == user_id)
        )

        businesses = result.scalars().all()

    if businesses:

        text = "💼 <b>Твои бизнесы:</b>\n"

        for biz in businesses:
            text += f"\n🏢 {biz.type}"

    else:
        text = "💼 <b>У тебя нет бизнесов.</b>"

    await message.answer(
        text,
        reply_markup=back_to_profile(user_id),
        parse_mode="HTML"
    )
