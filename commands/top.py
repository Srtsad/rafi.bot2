from aiogram import Router, types
from aiogram.types import CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from database.models import User, Duel, Clan, async_session
from sqlalchemy import select, func
from utils import emoji

router = Router()

line = "- - - - - - - - - - - - - - - - - - - - - - - - - - - - - - "

# =========================
# Медали ТОП 10
# =========================
def medal(num):
    medals = {
        1: "🥇",
        2: "🥈",
        3: "🥉",
        4: "🏅",
        5: "🏅",
        6: "🏅",
        7: "🏅",
        8: "🏅",
        9: "🏅",
        10: "🏅"
    }
    return medals.get(num, f"{num}.")

# Получение ника
def get_name(u):
    return u.nickname or getattr(u, "tg_username", f"Игрок")

# =========================
# ТОП ОХОТЫ
# =========================
async def build_hunters_top(user_id=None):
    async with async_session() as session:
        result = await session.execute(select(User))
        users = result.scalars().all()

    def hunt_score(u):
        loot = u.loot or {}
        return (
            loot.get("🐗 Клык вепря", 0) +
            loot.get("👑 Голова альфа-волка", 0) * 3 +
            loot.get("🩸 Белая Кровь", 0) * 5 +
            loot.get("🐻 Шерсть Чёрного Клыка", 0) * 7
        )

    sorted_users = sorted(users, key=hunt_score, reverse=True)
    top = sorted_users[:10]

    text_msg = f"{emoji.ty14} <b>ТОП ОХОТЫ</b>\n{line}\n<blockquote>\n"

    for i, u in enumerate(top, 1):
        loot = u.loot or {}
        name = get_name(u)
        text_msg += (
            f"{medal(i)} <b>{name}</b>\n"
            f"🐗 {loot.get('🐗 Клык вепря',0)} | "
            f"👑 {loot.get('👑 Голова альфа-волка',0)} | "
            f"🩸 {loot.get('🩸 Белая Кровь',0)} | "
            f"🐻 {loot.get('🐻 Шерсть Чёрного Клыка',0)}\n\n"
        )

    text_msg += "</blockquote>\n" + line

    # Ваше место
    if user_id:
        rank = next((i + 1 for i, u in enumerate(sorted_users) if u.user_id == user_id), None)
        if rank:
            text_msg += f"\n<b>Ваше место:</b> {rank}"

    return text_msg

# =========================
# ТОП ДЕНЕГ
# =========================
async def build_money_top(user_id=None):
    async with async_session() as session:
        result = await session.execute(select(User))
        users = result.scalars().all()

    sorted_users = sorted([u for u in users if u.money > 0], key=lambda u: u.money, reverse=True)
    top = sorted_users[:10]

    text_msg = f"{emoji.ty15} <b>ТОП БОГАЧЕЙ</b>\n{line}\n<blockquote>\n"

    for i, u in enumerate(top, 1):
        name = get_name(u)
        money = "{:,}".format(u.money).replace(",", ".")
        text_msg += (
            f"{medal(i)} <b>{name}</b>\n"
            f"💵 {money}$\n\n"
        )

    text_msg += "</blockquote>\n" + line

    # Ваше место
    if user_id:
        rank = next((i + 1 for i, u in enumerate(sorted_users) if u.user_id == user_id), None)
        if rank:
            text_msg += f"\n<b>Ваше место:</b> {rank}"

    return text_msg

# =========================
# ТОП ИГР
# =========================
async def build_games_top(user_id=None):
    async with async_session() as session:
        result = await session.execute(select(User))
        users = result.scalars().all()

    sorted_users = sorted([u for u in users if u.games_played > 0], key=lambda u: u.games_played, reverse=True)
    top = sorted_users[:10]

    text_msg = f"{emoji.ty16} <b>ТОП ИГРОКОВ</b>\n{line}\n<blockquote>\n"

    for i, u in enumerate(top, 1):
        name = get_name(u)
        text_msg += (
            f"{medal(i)} <b>{name}</b>\n"
            f"🎲 Игр сыграно: {u.games_played}\n\n"
        )

    text_msg += "</blockquote>\n" + line

    if user_id:
        rank = next((i + 1 for i, u in enumerate(sorted_users) if u.user_id == user_id), None)
        if rank:
            text_msg += f"\n<b>Ваше место:</b> {rank}"

    return text_msg

# =========================
# ТОП ДУЭЛЕЙ
# =========================
async def build_duel_top(user_id=None):
    async with async_session() as session:
        result = await session.execute(
            select(Duel.p1.label("winner"), func.count(Duel.id).label("wins"))
            .where((Duel.status == "end") & (Duel.p2 != None))
            .group_by(Duel.p1)
            .order_by(func.count(Duel.id).desc())
        )
        top_data = result.all()

        users_result = await session.execute(select(User))
        users = {u.user_id: u for u in users_result.scalars().all()}

    text_msg = f"{emoji.ty17} <b>ТОП ДУЭЛЕЙ</b>\n{line}\n<blockquote>\n"

    for i, (uid, wins) in enumerate(top_data[:10], 1):
        user = users.get(uid)
        name = get_name(user) if user else "Игрок"
        text_msg += (
            f"{medal(i)} <b>{name}</b>\n"
            f"🏆 Побед: {wins}\n\n"
        )

    text_msg += "</blockquote>\n" + line

    if user_id:
        rank = next((i + 1 for i, (uid, _) in enumerate(top_data) if uid == user_id), None)
        if rank:
            text_msg += f"\n<b>Ваше место:</b> {rank}"

    return text_msg

# =========================
# ТОП КЛАНОВ
# =========================
async def build_clans_top(user_clan_id=None):
    async with async_session() as session:
        result = await session.execute(select(Clan).order_by(Clan.rating.desc()))
        clans = result.scalars().all()

    text_msg = f"{emoji.ty18} <b>ТОП КЛАНОВ</b>\n{line}\n<blockquote>\n"

    for i, c in enumerate(clans[:10], 1):
        text_msg += (
            f"{medal(i)} <b>{c.name}</b>\n"
            f"💎 Рейтинг: {c.rating} | 🏆 Побед: {c.wins}\n\n"
        )

    text_msg += "</blockquote>\n" + line

    if user_clan_id:
        rank = next((i + 1 for i, c in enumerate(clans) if c.id == user_clan_id), None)
        if rank:
            text_msg += f"\n<b>Ваше место:</b> {rank}"

    return text_msg

# =========================
# ТОП РЕЙТИНГА
# =========================
async def build_rating_top(user_id=None):
    async with async_session() as session:
        result = await session.execute(select(User))
        users = result.scalars().all()

    sorted_users = sorted(users, key=lambda u: u.rating, reverse=True)
    top = sorted_users[:10]

    text_msg = f"⭐ <b>ТОП РЕЙТИНГА</b>\n{line}\n<blockquote>\n"

    for i, u in enumerate(top, 1):
        name = get_name(u)
        text_msg += f"{medal(i)} <b>{name}</b>\n📊 Рейтинг: {u.rating}\n\n"

    text_msg += "</blockquote>\n" + line

    if user_id:
        rank = next((i + 1 for i, u in enumerate(sorted_users) if u.user_id == user_id), None)
        if rank:
            text_msg += f"\n<b>Ваше место:</b> {rank}"

    return text_msg

# =========================
# КНОПКИ
# =========================
def top_keyboard():
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="🏹 Охота", callback_data="top_hunters"),
                InlineKeyboardButton(text="🎮 Игры", callback_data="top_games")
            ],
            [
                InlineKeyboardButton(text="💰 Деньги", callback_data="top_money"),
                InlineKeyboardButton(text="⚔️ Дуэли", callback_data="top_duels")
            ],
            [
                InlineKeyboardButton(text="🏰 Кланы", callback_data="top_clans"),
                InlineKeyboardButton(text="⭐ Рейтинг", callback_data="top_rating")
            ]
        ]
    )

# =========================
# КОМАНДА ТОП
# =========================
@router.message(lambda m: m.text.lower() == "топ")
async def show_top_menu(message: types.Message):
    await message.answer("<b>🏆 Выберите список топ игроков проекта:</b>", reply_markup=top_keyboard())
# =========================
# Отдельные команды Топ
# =========================

@router.message(lambda m: m.text.lower() == "топ охоты")
async def cmd_top_hunt(message: types.Message):
    await message.answer(await build_hunters_top(user_id=message.from_user.id), parse_mode="HTML")

@router.message(lambda m: m.text.lower() == "форбс")
async def cmd_top_money(message: types.Message):
    await message.answer(await build_money_top(user_id=message.from_user.id), parse_mode="HTML")

@router.message(lambda m: m.text.lower() == "топ игр")
async def cmd_top_games(message: types.Message):
    await message.answer(await build_games_top(user_id=message.from_user.id), parse_mode="HTML")

# <<< ВСТАВЬ СЮДА >>>
@router.message(lambda m: m.text.lower() == "топ рейтинг")
async def cmd_top_rating(message: types.Message):
    await message.answer(await build_rating_top(user_id=message.from_user.id), parse_mode="HTML")

@router.message(lambda m: m.text.lower() == "топ дуэлей")
async def cmd_top_duels(message: types.Message):
    await message.answer(await build_duel_top(user_id=message.from_user.id), parse_mode="HTML")
# =========================
# CALLBACK
# =========================
@router.callback_query(lambda c: c.data.startswith("top_"))
async def callback_top(cb: CallbackQuery):
    data = cb.data
    user_id = cb.from_user.id

    if data == "top_hunters":
        text_msg = await build_hunters_top(user_id=user_id)
    elif data == "top_games":
        text_msg = await build_games_top(user_id=user_id)
    elif data == "top_money":
        text_msg = await build_money_top(user_id=user_id)
    elif data == "top_duels":
        text_msg = await build_duel_top(user_id=user_id)
    elif data == "top_clans":
        async with async_session() as session:
            result = await session.execute(select(User).where(User.user_id == user_id))
            user = result.scalar()
            clan_id = user.clan_id if user else None
        text_msg = await build_clans_top(user_clan_id=clan_id)
    elif data == "top_rating":
        text_msg = await build_rating_top(user_id=user_id)

    await cb.message.edit_text(
        text_msg,
        parse_mode="HTML",
        reply_markup=top_keyboard()
    )
    await cb.answer()
