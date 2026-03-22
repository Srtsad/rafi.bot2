from aiogram import Router, types
from aiogram.types import CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from database.models import User, Duel, Clan, async_session
from sqlalchemy import select, func

router = Router()

# =========================
# Топ охоты через базу
# =========================
LOOT_PRICES = {
    "🥩 Мясо": 2000,
    "🦴 Кости зверя": 2000,
    "🪶 Перья": 2500,
    "🪶 Перья беркута": 5500,
    "🦌 Обычная шкура": 6000,
    "🐗 Клык вепря": 10000,
    "🐺 Шкура волка": 30000,
    "🦅 Перо беркута": 20000,
    "🐻 Коготь медведя": 30000,
    "🦌 Рога оленя": 20000,
    "🐻‍🦷 Зуб старого медведя": 90000,
    "🐻‍🦴 Кость старого медведя": 95000,
    "🐻‍🦷 Клык старого медведя": 100000,
    "🐻‍🐾 Коготь старого медведя": 110000,
    "🐻‍💀 Череп старого медведя": 115000,
    "🐺👑 Шкура альфа-волка": 240000,
    "🦌 Рога матёрого оленя": 200000,
    "🐆 Шкура рыси": 170000,
    "🦌 Сердце альфа-оленя": 170000,
    "🦌❤️ Сердце вожака оленя": 110000,
    "👁🐺 Глаз ночного волка": 130000,
    "🦉 Череп совы": 120000,
    "🦉 Череп лесной совы": 120000,
    "👑 Голова альфа-волка": 200000,
    "🩸 Белая Кровь": 1800000,
    "🌑 Мех Безрыкого": 1300000,
    "🫎 Рог Ракла": 1500000,
    "🐻 Коготь Бурого": 1700000,
    "👑 Клок шерсти Графа": 2500000,
    "🐻‍❄️ Мех с лапы": 2100000,
    "🐻 Шерсть Чёрного Клыка": 3200000
}

async def build_hunters_top():
    async with async_session() as session:
        result = await session.execute(select(User))
        users = result.scalars().all()

    def hunt_score(u):
        loot = u.loot or {}
        return (
            sum(loot.get(k, 0) for k in ["🐗 Клык вепря", "🐺 Шкура волка"]) +
            sum(loot.get(k, 0) * 3 for k in ["👑 Голова альфа-волка"]) +
            sum(loot.get(k, 0) * 5 for k in ["🩸 Белая Кровь"]) +
            sum(loot.get(k, 0) * 7 for k in ["🐻 Шерсть Чёрного Клыка"])
        )

    top = sorted(users, key=hunt_score, reverse=True)[:10]

    text_msg = "🏆 <b>ТОП ОХОТНИКОВ</b>\n━━━━━━━━━━━━━━\n"
    for i, u in enumerate(top, 1):
        loot = u.loot or {}
        # Вместо упоминания просто показываем никнейм или telegram username
        name = u.nickname or getattr(u, "tg_username", f"Игрок {u.user_id}")
        text_msg += (
            f"{i}️⃣ {name} — 🐺 Редкая ×{loot.get('🐗 Клык вепря',0)} | "
            f"💎 Эпическая ×{loot.get('👑 Голова альфа-волка',0)} | "
            f"💠 Мифическая ×{loot.get('🩸 Белая Кровь',0)} | "
            f"🌟 Легендарная ×{loot.get('🐻 Шерсть Чёрного Клыка',0)}\n"
        )

    if not top:
        text_msg += "Пока нет игроков\n"
    text_msg += "━━━━━━━━━━━━━━\n💡 Чем больше редких и эпических трофеев — тем выше топ"
    return text_msg

# =========================
# Топ по деньгам
# =========================
async def build_forbes_top():
    async with async_session() as session:
        result = await session.execute(
            select(User).where(User.money > 0).order_by(User.money.desc()).limit(10)
        )
        users = result.scalars().all()

    text_msg = "💰 <b>ТОП 10 FORBES</b>\n\n"
    if not users:
        text_msg += "Пока нет игроков с деньгами"
        return text_msg
    for i, u in enumerate(users, 1):
        name = u.nickname or getattr(u, "tg_username", f"Игрок {u.user_id}")
        money = u.money
        text_msg += f"{i}. {name} — {money:,}$\n"
    return text_msg

# =========================
# Топ по играм
# =========================
async def build_games_top():
    async with async_session() as session:
        result = await session.execute(
            select(User).where(User.games_played > 0).order_by(User.games_played.desc()).limit(10)
        )
        users = result.scalars().all()

    text_msg = "🏆 <b>ТОП 10 ИГРОКОВ ПО КОЛИЧЕСТВУ ИГР</b> 🏆\n\n"
    if not users:
        text_msg += "Пока нет игроков"
        return text_msg
    for i, u in enumerate(users, 1):
        name = u.nickname or getattr(u, "tg_username", f"Игрок {u.user_id}")
        games = u.games_played
        text_msg += f"{i}. {name} — 🎲 {games} игр\n"
    return text_msg

# =========================
# Топ дуэлей через базу
# =========================
async def build_duel_top():
    async with async_session() as session:
        result = await session.execute(
            select(Duel.p1.label("winner"), func.count(Duel.id).label("wins"))
            .where(
                (Duel.status == "end") &
                (Duel.p2 != None)
            )
            .group_by(Duel.p1)
            .order_by(func.count(Duel.id).desc())
            .limit(10)
        )
        top = result.all()

    if not top:
        return "⚔️ Нет побед в дуэлях"

    text_msg = "🏆 <b>ТОП ДУЭЛЯНТОВ</b>\n━━━━━━━━━━━━━━\n"
    for i, (uid, wins) in enumerate(top, 1):
        text_msg += f"{i}. Игрок {uid} — {wins} побед\n"
    return text_msg

# =========================
# Топ кланов
# =========================
async def build_clans_top():
    async with async_session() as session:
        result = await session.execute(
            select(Clan).order_by(Clan.rating.desc()).limit(10)
        )
        clans = result.scalars().all()

    if not clans:
        return "🏰 Пока нет кланов"

    text_msg = "🏰 <b>ТОП 10 КЛАНОВ</b>\n━━━━━━━━━━━━━━\n"
    for i, c in enumerate(clans, 1):
        text_msg += f"{i}. {c.name} — 💎 Репутация: {c.rating} | 🏆 Победы: {c.wins}\n"
    return text_msg

# =========================
# Клавиатура топов
# =========================
def top_keyboard():
    kb = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="🏹 Топ охоты", callback_data="top_hunters"),
                InlineKeyboardButton(text="🎮 Топ игр", callback_data="top_games")
            ],
            [
                InlineKeyboardButton(text="💰 Форбс", callback_data="top_forbes"),
                InlineKeyboardButton(text="⚔️ Топ дуэлей", callback_data="top_duels")
            ],
            [
                InlineKeyboardButton(text="🏰 Топ кланов", callback_data="top_clans")
            ]
        ]
    )
    return kb

# =========================
# Команды через текст
# =========================
@router.message(lambda m: m.text.lower() == "топы")
async def show_top_menu(message: types.Message):
    await message.answer("Выберите топ:", reply_markup=top_keyboard())

@router.message(lambda m: m.text.lower() in ["форбс", "топ денег"])
async def text_forbes(message: types.Message):
    text_msg = await build_forbes_top()
    await message.answer(text_msg, parse_mode="HTML")

@router.message(lambda m: m.text.lower() in ["топ игр", "топ игры"])
async def text_games(message: types.Message):
    text_msg = await build_games_top()
    await message.answer(text_msg, parse_mode="HTML")

@router.message(lambda m: m.text.lower() in ["топ охоты", "топ охотников"])
async def text_hunters(message: types.Message):
    text_msg = await build_hunters_top()
    await message.answer(text_msg, parse_mode="HTML")

@router.message(lambda m: m.text.lower() in ["топ дуэлей", "дуэли"])
async def text_duels(message: types.Message):
    text_msg = await build_duel_top()
    await message.answer(text_msg, parse_mode="HTML")

@router.message(lambda m: m.text.lower() in ["топ кланов", "кланы"])
async def text_clans(message: types.Message):
    text_msg = await build_clans_top()
    await message.answer(text_msg, parse_mode="HTML")

# =========================
# Кнопки топов
# =========================
@router.callback_query(lambda c: c.data.startswith("top_"))
async def callback_top(cb: CallbackQuery):
    data = cb.data
    text_msg = ""
    if data == "top_hunters":
        text_msg = await build_hunters_top()
    elif data == "top_games":
        text_msg = await build_games_top()
    elif data == "top_forbes":
        text_msg = await build_forbes_top()
    elif data == "top_duels":
        text_msg = await build_duel_top()
    elif data == "top_clans":
        text_msg = await build_clans_top()
    await cb.message.edit_text(text_msg, parse_mode="HTML", reply_markup=top_keyboard())
    await cb.answer()
