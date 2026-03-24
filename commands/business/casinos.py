# Файл: commands/business/casino.py

import time
import asyncio
from random import randint
from aiogram import Router, types, F
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from sqlalchemy import select
from database.models import async_session, User, Business
from utils.helpers import get_mention, get_player, save_player
from utils.rating import update_user_rating

casinos_router = Router()

# ======================
# НАСТРОЙКИ
# ======================
CASINO_PRICE = 400_000_000
TABLE_PRICE = 10_000_000
CYCLE_SECONDS = 3600  # 1 час

UPGRADES_CASINO = [
    {"level": 0, "income": 800_000, "max_tables": 5, "max_cash": 4_000_000, "price": 0},
    {"level": 1, "income": 1_500_000, "max_tables": 10, "max_cash": 7_050_000, "price": 70_000_000},
    {"level": 2, "income": 1_900_000, "max_tables": 20, "max_cash": 15_000_000, "price": 130_000_000},
    {"level": 3, "income": 2_200_000, "max_tables": 40, "max_cash": 30_000_000, "price": 280_000_000},
]

# ======================
# БАЗА
# ======================
async def get_casino(user_id):
    async with async_session() as session:
        result = await session.execute(
            select(Business).where(Business.owner_id == user_id, Business.type == "casino")
        )
        biz = result.scalar_one_or_none()
        if not biz:
            return None

        level = biz.level
        upgrade = UPGRADES_CASINO[min(level, 3)]

        return {
            "owned": True,
            "status": "active" if biz.status == "active" else "closed",
            "level": level,
            "tables": biz.items,
            "income": upgrade["income"],
            "cycle": biz.cycle,
            "last_cycle": biz.last_cycle,
            "cashbox": biz.income,
            "total_earned": biz.total_earned,
            "upgrades": biz.upgrades,
            "max_tables": upgrade["max_tables"],
            "max_cash": upgrade["max_cash"]
        }

async def update_casino(user_id, casino):
    async with async_session() as session:
        result = await session.execute(
            select(Business).where(Business.owner_id == user_id, Business.type == "casino")
        )
        biz = result.scalar_one()
        biz.status = "active" if casino["status"] == "active" else "closed"
        biz.level = casino["level"]
        biz.items = casino["tables"]
        biz.income = casino["cashbox"]
        biz.last_cycle = casino["last_cycle"]
        biz.total_earned = casino["total_earned"]
        biz.upgrades = casino["upgrades"]
        await session.commit()

# ======================
# КНОПКИ
# ======================
def casino_main_kb(user_id):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="▶ Открыть казино", callback_data=f"casino_open_{user_id}")],
        [InlineKeyboardButton(text="🎰 Закупить столы", callback_data=f"casino_buytables_{user_id}")],
        [InlineKeyboardButton(text="💰 Забрать банк", callback_data=f"casino_take_{user_id}")],
        [InlineKeyboardButton(text="📊 Информация", callback_data=f"casino_info_{user_id}")],
        [InlineKeyboardButton(text="⬆ Улучшения", callback_data=f"casino_upgrades_{user_id}")]
    ])

def casino_back_kb(user_id):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="⬅ Назад", callback_data=f"casino_back_{user_id}")]
    ])

def casino_upgrades_kb(casino, user_id):
    buttons = []
    if casino["level"] < 3:
        buttons.append([InlineKeyboardButton(text="⬆ Улучшить", callback_data=f"casino_upgrade_{user_id}")])
    buttons.append([InlineKeyboardButton(text="⬅ Назад", callback_data=f"casino_back_{user_id}")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)

# ======================
# ЦИКЛ ДОХОДА
# ======================
async def casino_process_cycle(bot, user_id, casino):
    if not casino["owned"] or casino["status"] != "active":
        return

    now = time.time()
    last = casino.get("last_cycle", now)
    cycles = int((now - last) // casino["cycle"])
    if cycles <= 0:
        return

    for _ in range(cycles):
        if casino["tables"] <= 0:
            casino["status"] = "closed"
            await bot.send_message(user_id, "⚠️ Казино остановлено: закончились столы!")
            break
        if casino["cashbox"] >= casino["max_cash"]:
            casino["status"] = "closed"
            await bot.send_message(user_id, "💰 Касса заполнена! Казино остановлено.")
            break

        casino["tables"] -= 1
        profit = randint(int(casino["income"]*0.7), int(casino["income"]*1.3))
        casino["cashbox"] += profit
        casino["total_earned"] += profit
        if casino["cashbox"] > casino["max_cash"]:
            casino["cashbox"] = casino["max_cash"]

    casino["last_cycle"] = now
    await update_casino(user_id, casino)

async def casino_background_worker(bot):
    while True:
        async with async_session() as session:
            result = await session.execute(select(Business).where(Business.type == "casino"))
            casinos = result.scalars().all()
        for biz in casinos:
            casino = await get_casino(biz.owner_id)
            if casino:
                await casino_process_cycle(bot, biz.owner_id, casino)
        await asyncio.sleep(60)

@casinos_router.startup()
async def start_casino_background(bot):
    asyncio.create_task(casino_background_worker(bot))

# ======================
# КОМАНДЫ
# ======================
@casinos_router.message(F.text.lower() == "купить казино")
async def buy_casino(message: types.Message):
    user_id = message.from_user.id
    async with async_session() as session:
        result = await session.execute(select(User).where(User.user_id == user_id))
        player = result.scalar_one()
        result = await session.execute(select(Business).where(Business.owner_id == user_id, Business.type=="casino"))
        biz = result.scalar_one_or_none()
        if biz:
            await message.answer("⚠️ У вас уже есть казино!")
            return
        if player.money < CASINO_PRICE:
            await message.answer("❌ Недостаточно денег")
            return
        player.money -= CASINO_PRICE
        session.add(player)
        biz = Business(owner_id=user_id, type="casino", level=0, status="closed",
                       cycle=CYCLE_SECONDS, last_cycle=time.time(), income=0, items=0,
                       total_earned=0, upgrades=0)
        session.add(biz)
        await session.commit()
        # 🔹 обновляем рейтинг сразу
        await update_user_rating(player.user_id)
    await message.answer("🎰 Казино куплено! Используйте 'Моё казино'")

@casinos_router.message(F.text.lower() == "продать казино")
async def sell_casino(message: types.Message):
    user_id = message.from_user.id
    async with async_session() as session:
        result = await session.execute(select(User).where(User.user_id==user_id))
        player = result.scalar_one()
        result = await session.execute(select(Business).where(Business.owner_id==user_id, Business.type=="casino"))
        biz = result.scalar_one_or_none()
        if not biz:
            await message.answer("⚠️ У вас нет казино!")
            return
        refund = int(CASINO_PRICE*0.75)
        player.money += refund
        if biz:
            await session.delete(biz)
        await session.commit()
        # 🔹 обновляем рейтинг сразу
        await update_user_rating(player.user_id)
    await message.answer(f"🎰 Казино продано! Вы получили {refund:,}$")

# ======================
# МЕНЮ
# ======================
async def refresh_casino_menu(target, casino):
    user_id = target.from_user.id
    status = "🟢 Открыто" if casino["status"] == "active" else "🔴 Закрыто"
    remaining = max(0, int(casino["cycle"] - (time.time() - casino.get("last_cycle", 0))))
    minutes, seconds = divmod(remaining, 60)

    text = (
        f"🎰 КАЗИНО\n━━━━━━━━━━━━━━\n"
        f"Статус: {status}\n"
        f"Уровень: {casino['level']}/3\n\n"
        f"🎲 Столы: {casino['tables']} / {casino['max_tables']} (Цена партии: {TABLE_PRICE:,}$)\n"
        f"💰 В банке: {casino['cashbox']:,}$\n"
        f"💵 Потенциальный доход: {casino['income']:,}$ / 1h\n"
        f"⏱ Цикл дохода: 1h\n"
        f"⏳ До следующего цикла: {minutes:02d}:{seconds:02d}"
    )
    if isinstance(target, types.CallbackQuery):
        await target.message.edit_text(text, reply_markup=casino_main_kb(user_id))
    else:
        await target.answer(text, reply_markup=casino_main_kb(user_id))

@casinos_router.message(F.text.lower() == "моё казино")
async def my_casino(message: types.Message):
    user_id = message.from_user.id
    casino = await get_casino(user_id)
    if not casino:
        await message.answer("⚠️ У вас нет казино!")
        return
    await casino_process_cycle(message.bot, user_id, casino)
    await refresh_casino_menu(message, casino)

# ======================
# CALLBACKS
# ======================
async def protect_owner(call: types.CallbackQuery) -> bool:
    if call.data and call.data.split("_")[-1].isdigit():
        owner_id = int(call.data.split("_")[-1])
        if call.from_user.id != owner_id:
            await call.answer("⛓ Это не ваша кнопка.", show_alert=True)
            return False
    return True

@casinos_router.callback_query(F.data.startswith("casino_"))
async def casino_callbacks(call: types.CallbackQuery):
    if not await protect_owner(call):
        return
    user_id = call.from_user.id
    casino = await get_casino(user_id)
    data = call.data

    if data.startswith("casino_open_"):
        if casino["status"] == "active":
            await call.answer("Казино уже открыто!", show_alert=True)
            return
        if casino["tables"] <= 0:
            await call.answer("❌ Нет столов для игры", show_alert=True)
            return
        casino["status"] = "active"
        casino["last_cycle"] = time.time()
        await update_casino(user_id, casino)
        await call.answer("▶ Казино открыто! Клиенты приходят 🎲")
        await refresh_casino_menu(call, casino)

    elif data.startswith("casino_buytables_"):
        if casino["tables"] >= casino["max_tables"]:
            await call.answer("⚠️ Уже полный зал столов", show_alert=True)
            return
        async with async_session() as session:
            result = await session.execute(select(User).where(User.user_id==user_id))
            player = result.scalar_one()
            if player.money < TABLE_PRICE:
                await call.answer("❌ Недостаточно денег", show_alert=True)
                return
            player.money -= TABLE_PRICE
            casino["tables"] = casino["max_tables"]
            session.add(player)
            await update_casino(user_id, casino)
            await session.commit()
        await call.answer("🎲 Столы закуплены!", show_alert=True)
        await refresh_casino_menu(call, casino)

    elif data.startswith("casino_take_"):
        if casino["cashbox"] <= 0:
            await call.answer("⚠️ Банк пустой!", show_alert=True)
            return
        async with async_session() as session:
            result = await session.execute(select(User).where(User.user_id==user_id))
            player = result.scalar_one()
            player.biz_account += casino["cashbox"]
            casino["cashbox"] = 0
            session.add(player)
            await update_casino(user_id, casino)
            await session.commit()
        await call.answer("💰 Деньги зачислены на бизнес счёт", show_alert=True)
        await refresh_casino_menu(call, casino)

    elif data.startswith("casino_info_"):
        mention = await get_mention(user_id, call.from_user.first_name)
        upgrade = UPGRADES_CASINO[min(casino['level'],3)]
        text = (
            "📊 СТАТУС КАЗИНО\n━━━━━━━━━━━━━━\n"
            f"👤 Владелец: {mention}\n"
            f"🎰 Тип: Казино\n"
            f"📈 Уровень: {casino['level']}/3\n"
            f"🎲 Столы: {casino['tables']} / {upgrade['max_tables']}\n"
            f"💰 В банке: {casino['cashbox']:,}$\n"
            f"💵 Доход: {upgrade['income']:,}$ / 1h\n\n"
            f"📊 Всего заработано: {casino['total_earned']:,}$\n"
            f"⬆ Улучшений: {casino['upgrades']}/3"
        )
        await call.message.edit_text(text, reply_markup=casino_back_kb(user_id))

    elif data.startswith("casino_back_"):
        await refresh_casino_menu(call, casino)

    elif data.startswith("casino_upgrades_") or data.startswith("casino_upgrade_"):
        level = casino["level"]
        async with async_session() as session:
            result = await session.execute(select(User).where(User.user_id==user_id))
            player = result.scalar_one()
            if data.startswith("casino_upgrade_"):
                if level >= 3:
                    await call.answer("⚠️ Максимальный уровень", show_alert=True)
                    return
                price = UPGRADES_CASINO[level+1]["price"]
                if player.money < price:
                    await call.answer("❌ Недостаточно денег", show_alert=True)
                    return
                player.money -= price
                casino["level"] += 1
                casino["upgrades"] += 1
                upgrade = UPGRADES_CASINO[casino["level"]]
                casino["income"] = upgrade["income"]
                casino["max_tables"] = upgrade["max_tables"]
                casino["max_cash"] = upgrade["max_cash"]
                session.add(player)
                await update_casino(user_id, casino)
                await session.commit()
                await call.answer("⬆ Казино улучшено!", show_alert=True)
                level = casino["level"]

        if level >= 3:
            text = "✅ Максимальный уровень!"
        else:
            next_upgrade = UPGRADES_CASINO[level+1]
            text = (
                f"⬆ УЛУЧШЕНИЯ КАЗИНО {level+1}/3\n"
                "━━━━━━━━━━━━━━\n"
                f"💵 Доход: {next_upgrade['income']:,}$\n"
                f"🎲 Склад: {next_upgrade['max_tables']}\n"
                f"💰 Максимальный банк: {next_upgrade['max_cash']:,}$\n\n"
                f"Следующее улучшение:\n💰 Цена: {next_upgrade['price']:,}$\n"
                f"Уровень {level+2}"
            )
        await call.message.edit_text(text, reply_markup=casino_upgrades_kb(casino, user_id))