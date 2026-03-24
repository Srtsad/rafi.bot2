# Файл: commands/business/corporation.py

import time
import asyncio
from random import randint
from aiogram import Router, types, F
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from sqlalchemy import select
from database.models import async_session, User, Business
from utils.helpers import get_mention, get_player, save_player
from utils.rating import update_user_rating
corp_router = Router()

# ======================
# НАСТРОЙКИ
# ======================
CORP_PRICE = 9_000_000_000
STOCK_PRICE = 250_000_000  # цена партии материалов
CYCLE_SECONDS = 3600  # 1 час

UPGRADES_CORP = [
    {"level": 0, "income": 90_000_000, "max_stock": 10, "max_cash": 5_000_000_000, "price": 0},
    {"level": 1, "income": 120_000_000, "max_stock": 25, "max_cash": 8_200_000_000, "price": 900_000_000},
    {"level": 2, "income": 150_050_000, "max_stock": 50, "max_cash": 9_500_000_000, "price": 1_000_000_000},
    {"level": 3, "income": 180_000_000, "max_stock": 100, "max_cash": 10_000_000_000, "price": 5_000_000_000},
]

# ======================
# БАЗА
# ======================
async def get_corp(user_id):
    async with async_session() as session:
        result = await session.execute(
            select(Business).where(Business.owner_id == user_id, Business.type == "corp")
        )
        corp = result.scalar_one_or_none()
        if not corp:
            return None
        level = corp.level
        upgrade = UPGRADES_CORP[min(level, 3)]
        return {
            "owned": True,
            "status": "active" if corp.status == "active" else "closed",
            "level": level,
            "stock": corp.items,
            "income": upgrade["income"],
            "cycle": corp.cycle,
            "last_cycle": corp.last_cycle,
            "cashbox": corp.income,
            "total_earned": corp.total_earned,
            "upgrades": corp.upgrades,
            "max_stock": upgrade["max_stock"],
            "max_cash": upgrade["max_cash"]
        }

async def update_corp(user_id, corp_data):
    async with async_session() as session:
        result = await session.execute(
            select(Business).where(Business.owner_id == user_id, Business.type == "corp")
        )
        corp = result.scalar_one()
        corp.status = "active" if corp_data["status"] == "active" else "closed"
        corp.level = corp_data["level"]
        corp.items = corp_data["stock"]
        corp.income = corp_data["cashbox"]
        corp.last_cycle = corp_data["last_cycle"]
        corp.total_earned = corp_data["total_earned"]
        corp.upgrades = corp_data["upgrades"]
        await session.commit()

# ======================
# КНОПКИ
# ======================
def corp_main_kb(user_id):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="▶ Открыть корпорацию", callback_data=f"corp_open_{user_id}")],
        [InlineKeyboardButton(text="🏗 Закупить материалы", callback_data=f"corp_buy_{user_id}")],
        [InlineKeyboardButton(text="💰 Забрать доход", callback_data=f"corp_take_{user_id}")],
        [InlineKeyboardButton(text="📊 Информация", callback_data=f"corp_info_{user_id}")],
        [InlineKeyboardButton(text="⬆ Улучшения", callback_data=f"corp_upgrades_{user_id}")]
    ])

def corp_back_kb(user_id):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="⬅ Назад", callback_data=f"corp_back_{user_id}")]
    ])

def corp_upgrades_kb(corp_data, user_id):
    buttons = []
    if corp_data["level"] < 3:
        buttons.append([InlineKeyboardButton(text="⬆ Улучшить", callback_data=f"corp_upgrade_{user_id}")])
    buttons.append([InlineKeyboardButton(text="⬅ Назад", callback_data=f"corp_back_{user_id}")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)

# ======================
# ЦИКЛ ДОХОДА
# ======================
async def corp_process_cycle(bot, user_id, corp_data):
    if not corp_data["owned"] or corp_data["status"] != "active":
        return
    now = time.time()
    last = corp_data.get("last_cycle", now)
    cycles = int((now - last) // corp_data["cycle"])
    if cycles <= 0:
        return

    for _ in range(cycles):
        if corp_data["stock"] <= 0:
            corp_data["status"] = "closed"
            await bot.send_message(user_id, "⚠️ Корпорация остановлена: нет материалов!")
            break
        if corp_data["cashbox"] >= corp_data["max_cash"]:
            corp_data["status"] = "closed"
            await bot.send_message(user_id, "💰 Касса корпорации полна, доход остановлен!")
            break
        corp_data["stock"] -= 1
        profit = randint(int(corp_data["income"]*0.7), int(corp_data["income"]*1.3))
        corp_data["cashbox"] += profit
        corp_data["total_earned"] += profit
        if corp_data["cashbox"] > corp_data["max_cash"]:
            corp_data["cashbox"] = corp_data["max_cash"]

    corp_data["last_cycle"] = now
    await update_corp(user_id, corp_data)

# ======================
# ФОНОВЫЙ ВОРКЕР
# ======================
async def corp_background_worker(bot):
    while True:
        async with async_session() as session:
            result = await session.execute(select(Business).where(Business.type == "corp"))
            corps = result.scalars().all()
        for corp in corps:
            corp_data = await get_corp(corp.owner_id)
            if corp_data:
                await corp_process_cycle(bot, corp.owner_id, corp_data)
        await asyncio.sleep(60)

@corp_router.startup()
async def start_corp_background(bot):
    asyncio.create_task(corp_background_worker(bot))

# ======================
# ЗАЩИТА КНОПОК
# ======================
async def protect_owner(call: types.CallbackQuery) -> bool:
    if call.data and call.data.split("_")[-1].isdigit():
        owner_id = int(call.data.split("_")[-1])
        if call.from_user.id != owner_id:
            await call.answer("⛓ Это не ваша кнопка.", show_alert=True)
            return False
    return True

# ======================
# КОМАНДЫ
# ======================
@corp_router.message(F.text.lower() == "купить корпорацию")
async def buy_corp(message: types.Message):
    user_id = message.from_user.id
    async with async_session() as session:
        result = await session.execute(select(User).where(User.user_id == user_id))
        player = result.scalar_one()
        result = await session.execute(select(Business).where(Business.owner_id == user_id, Business.type=="corp"))
        corp = result.scalar_one_or_none()
        if corp:
            await message.answer("⚠️ У вас уже есть корпорация 🏢!")
            return
        if player.money < CORP_PRICE:
            await message.answer("❌ Недостаточно денег")
            return
        player.money -= CORP_PRICE
        session.add(player)
        corp = Business(
            owner_id=user_id, type="corp", level=0, status="closed",
            cycle=CYCLE_SECONDS, last_cycle=time.time(), income=0, items=0,
            total_earned=0, upgrades=0
        )
        session.add(corp)
        await session.commit()
        # 🔹 обновляем рейтинг сразу
        await update_user_rating(player.user_id)
    await message.answer("🏢 Корпорация куплена! Используйте команду 'Моя корпорация'")

@corp_router.message(F.text.lower() == "продать корпорацию")
async def sell_corp(message: types.Message):
    user_id = message.from_user.id
    async with async_session() as session:
        result = await session.execute(select(User).where(User.user_id == user_id))
        player = result.scalar_one()
        result = await session.execute(select(Business).where(Business.owner_id == user_id, Business.type=="corp"))
        corp = result.scalar_one_or_none()
        if not corp:
            await message.answer("⚠️ У вас нет корпорации 🏢!")
            return
        refund = int(CORP_PRICE * 0.75)
        player.money += refund
        if corp:
            await session.delete(corp)
        session.add(player)
        await session.commit()
        # 🔹 обновляем рейтинг сразу
        await update_user_rating(player.user_id)
    await message.answer(f"🏢 Корпорация продана! Вы получили {refund:,}$")

@corp_router.message(F.text.lower() == "моя корпорация")
async def my_corp(message: types.Message):
    user_id = message.from_user.id
    corp = await get_corp(user_id)
    if not corp:
        await message.answer("⚠️ У вас нет корпорации 🏢!")
        return
    await corp_process_cycle(message.bot, user_id, corp)
    status = "🟢 Открыта" if corp["status"] == "active" else "🔴 Закрыта"
    remaining = max(0, int(corp["cycle"] - (time.time() - corp.get("last_cycle", 0))))
    minutes, seconds = divmod(remaining, 60)
    text = (
        f"🏢 КОРПОРАЦИЯ\n━━━━━━━━━━━━━━\n"
        f"Статус: {status}\n"
        f"Уровень: {corp['level']}/3\n\n"
        f"🏗 Материалы: {corp['stock']} / {corp['max_stock']} (Цена партии: {STOCK_PRICE:,}$)\n"
        f"💰 В кассе: {corp['cashbox']:,}$\n"
        f"💵 Потенциальный доход: {corp['income']:,}$ / 1h\n"
        f"⏱ Цикл дохода: 1h\n"
        f"⏳ До следующего цикла: {minutes:02d}:{seconds:02d}"
    )
    await message.answer(text, reply_markup=corp_main_kb(user_id))

# ======================
# CALLBACKS
# ======================
@corp_router.callback_query(F.data.startswith("corp_"))
async def corp_callbacks(call: types.CallbackQuery):
    if not await protect_owner(call):
        return
    user_id = call.from_user.id
    corp = await get_corp(user_id)
    data = call.data

    if data.startswith("corp_open_"):
        if corp["status"] == "active":
            await call.answer("Корпорация уже открыта!", show_alert=True)
            return
        if corp["stock"] <= 0:
            await call.answer("❌ Нет материалов", show_alert=True)
            return
        corp["status"] = "active"
        corp["last_cycle"] = time.time()
        await update_corp(user_id, corp)
        await call.answer("▶ Корпорация запущена! Доход генерируется 🏗")
        await refresh_corp_menu(call, corp)

    elif data.startswith("corp_buy_"):
        if corp["stock"] >= corp["max_stock"]:
            await call.answer("⚠️ Склад полон", show_alert=True)
            return
        async with async_session() as session:
            result = await session.execute(select(User).where(User.user_id==user_id))
            player = result.scalar_one()
            if player.money < STOCK_PRICE:
                await call.answer("❌ Недостаточно денег", show_alert=True)
                return
            player.money -= STOCK_PRICE
            corp["stock"] = corp["max_stock"]
            session.add(player)
            await update_corp(user_id, corp)
            await session.commit()
        await call.answer("🏗 Материалы закуплены!", show_alert=True)
        await refresh_corp_menu(call, corp)

    elif data.startswith("corp_take_"):
        if corp["cashbox"] <= 0:
            await call.answer("⚠️ Касса пуста!", show_alert=True)
            return
        async with async_session() as session:
            result = await session.execute(select(User).where(User.user_id==user_id))
            player = result.scalar_one()
            player.biz_account += corp["cashbox"]
            corp["cashbox"] = 0
            session.add(player)
            await update_corp(user_id, corp)
            await session.commit()
        await call.answer("💰 Доход зачислен на бизнес счёт", show_alert=True)
        await refresh_corp_menu(call, corp)

    elif data.startswith("corp_info_"):
        mention = await get_mention(user_id, call.from_user.first_name)
        upgrade = UPGRADES_CORP[min(corp['level'],3)]
        text = (
            "📊 СТАТУС КОРПОРАЦИИ\n━━━━━━━━━━━━━━\n"
            f"👤 Владелец: {mention}\n"
            f"🏢 Тип: Корпорация\n"
            f"📈 Уровень: {corp['level']}/3\n"
            f"🏗 Материалы: {corp['stock']} / {upgrade['max_stock']}\n"
            f"💰 В кассе: {corp['cashbox']:,}$\n"
            f"💵 Доход: {upgrade['income']:,}$ / 1h\n\n"
            f"📊 Всего заработано: {corp['total_earned']:,}$\n"
            f"⬆ Улучшений: {corp['upgrades']}/3"
        )
        await call.message.edit_text(text, reply_markup=corp_back_kb(user_id))

    elif data.startswith("corp_back_"):
        await refresh_corp_menu(call, corp)

    elif data.startswith("corp_upgrades_") or data.startswith("corp_upgrade_"):
        level = corp["level"]
        async with async_session() as session:
            result = await session.execute(select(User).where(User.user_id==user_id))
            player = result.scalar_one()
            if data.startswith("corp_upgrade_"):
                if level >= 3:
                    await call.answer("⚠️ Максимальный уровень", show_alert=True)
                    return
                price = UPGRADES_CORP[level+1]["price"]
                if player.money < price:
                    await call.answer("❌ Недостаточно денег", show_alert=True)
                    return
                player.money -= price
                corp["level"] += 1
                corp["upgrades"] += 1
                upgrade = UPGRADES_CORP[corp["level"]]
                corp["income"] = upgrade["income"]
                corp["max_stock"] = upgrade["max_stock"]
                corp["max_cash"] = upgrade["max_cash"]
                session.add(player)
                await update_corp(user_id, corp)
                await session.commit()
                await call.answer("⬆ Корпорация улучшена!", show_alert=True)
                level = corp["level"]
        if level >= 3:
            text = "✅ Максимальный уровень!"
        else:
            next_upgrade = UPGRADES_CORP[level+1]
            text = (
                f"⬆ УЛУЧШЕНИЯ КОРПОРАЦИИ {level+1}/3\n"
                "━━━━━━━━━━━━━━\n"
                f"💵 Доход: {next_upgrade['income']:,}$\n"
                f"🏗 Склад: {next_upgrade['max_stock']}\n"
                f"💰 Максимальная касса: {next_upgrade['max_cash']:,}$\n\n"
                f"Следующее улучшение:\n💰 Цена: {next_upgrade['price']:,}$\n"
                f"Уровень {level+2}"
            )
        await call.message.edit_text(text, reply_markup=corp_upgrades_kb(corp, user_id))

async def refresh_corp_menu(call: types.CallbackQuery, corp):
    user_id = call.from_user.id
    status = "🟢 Открыта" if corp["status"] == "active" else "🔴 Закрыта"
    remaining = max(0, int(corp["cycle"] - (time.time() - corp.get("last_cycle", 0))))
    minutes, seconds = divmod(remaining, 60)
    text = (
        f"🏢 КОРПОРАЦИЯ\n━━━━━━━━━━━━━━\n"
        f"Статус: {status}\n"
        f"Уровень: {corp['level']}/3\n\n"
        f"🏗 Материалы: {corp['stock']} / {corp['max_stock']} (Цена партии: {STOCK_PRICE:,}$)\n"
        f"💰 В кассе: {corp['cashbox']:,}$\n"
        f"💵 Потенциальный доход: {corp['income']:,}$ / 1h\n"
        f"⏱ Цикл дохода: 1h\n"
        f"⏳ До следующего цикла: {minutes:02d}:{seconds:02d}"
    )
    await call.message.edit_text(text, reply_markup=corp_main_kb(user_id))