# Файл: commands/business/store.py

import time
import asyncio
from random import randint
from aiogram import Router, types, F
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from sqlalchemy import select
from database.models import async_session, User, Business
from utils.helpers import get_mention
from utils.rating import update_user_rating

store_router = Router()

STORE_PRICE = 12_000_000
STOCK_PRICE = 400_000
CYCLE_SECONDS = 3600  # 1 час

UPGRADES_STORE = [
    {"level": 0, "income": 50_000, "max_stock": 120, "max_cash": 70_000, "price": 0},
    {"level": 1, "income": 80_000, "max_stock": 250, "max_cash": 150_000, "price": 7_000_000},
    {"level": 2, "income": 120_000, "max_stock": 400, "max_cash": 300_000, "price": 12_000_000},
    {"level": 3, "income": 190_000, "max_stock": 600, "max_cash": 650_000, "price": 28_000_000},
]

# ======================
# БАЗА
# ======================

async def get_store(user_id):
    async with async_session() as session:
        result = await session.execute(
            select(Business).where(Business.owner_id == user_id, Business.type == "store")
        )
        biz = result.scalar_one_or_none()
        if not biz:
            return None

        level = biz.level
        upgrade = UPGRADES_STORE[min(level, 3)]
        return {
            "owned": True,
            "status": "working" if biz.status == "working" else "closed",
            "level": biz.level,
            "stock": biz.items,
            "income": upgrade["income"],
            "cycle": biz.cycle,
            "last_cycle": biz.last_cycle,
            "cashbox": biz.income,
            "total_earned": biz.total_earned,
            "upgrades": biz.upgrades,
            "max_stock": upgrade["max_stock"],
            "max_cash": upgrade["max_cash"]
        }

async def update_store(user_id, store):
    async with async_session() as session:
        result = await session.execute(
            select(Business).where(Business.owner_id == user_id, Business.type == "store")
        )
        biz = result.scalar_one()
        biz.status = "working" if store["status"] == "working" else "closed"
        biz.level = store["level"]
        biz.items = store["stock"]
        biz.income = store["cashbox"]
        biz.last_cycle = store["last_cycle"]
        biz.total_earned = store["total_earned"]
        biz.upgrades = store["upgrades"]
        await session.commit()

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
# КНОПКИ
# ======================

def store_main_kb(user_id):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="▶ Открыть магазин", callback_data=f"store_open_{user_id}")],
        [InlineKeyboardButton(text="📦 Закупить товар", callback_data=f"store_buy_{user_id}")],
        [InlineKeyboardButton(text="💰 Забрать выручку", callback_data=f"store_take_{user_id}")],
        [InlineKeyboardButton(text="📊 Информация", callback_data=f"store_info_{user_id}")],
        [InlineKeyboardButton(text="⬆ Улучшения", callback_data=f"store_upgrades_{user_id}")]
    ])

def store_back_kb(user_id):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="⬅ Назад", callback_data=f"store_back_{user_id}")]
    ])

def store_upgrades_kb(user_id, store):
    buttons = []
    if store["level"] < 3:
        buttons.append([InlineKeyboardButton(text="⬆ Улучшить", callback_data=f"store_upgrade_{user_id}")])
    buttons.append([InlineKeyboardButton(text="⬅ Назад", callback_data=f"store_back_{user_id}")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)

# ======================
# ЦИКЛ ДОХОДА
# ======================

async def store_process_cycle(bot, user_id, store):
    if store["status"] != "working":
        return
    now = time.time()
    last = store.get("last_cycle", now)
    cycles = int((now - last) // store["cycle"])
    if cycles <= 0:
        return
    for _ in range(cycles):
        if store["stock"] <= 0:
            store["status"] = "stopped"
            await bot.send_message(user_id, "⚠️ Магазин остановлен: закончились товары!")
            break
        if store["cashbox"] >= store["max_cash"]:
            store["status"] = "stopped"
            await bot.send_message(user_id, "💰 Касса заполнена, работа приостановлена!")
            break
        gain = randint(store["income"] // 2, store["income"] * 2)
        store["cashbox"] += gain
        store["total_earned"] += gain
        store["stock"] -= 1
        if store["cashbox"] > store["max_cash"]:
            store["cashbox"] = store["max_cash"]
    store["last_cycle"] = now
    await update_store(user_id, store)

# ======================
# ФОНОВЫЙ ВОРКЕР
# ======================

async def store_background_worker(bot):
    while True:
        async with async_session() as session:
            result = await session.execute(select(Business).where(Business.type == "store"))
            stores = result.scalars().all()
        for biz in stores:
            store = await get_store(biz.owner_id)
            if store:
                await store_process_cycle(bot, biz.owner_id, store)
        await asyncio.sleep(60)

@store_router.startup()
async def start_store_background(bot):
    asyncio.create_task(store_background_worker(bot))

# ======================
# ОБНОВЛЕНИЕ МЕНЮ
# ======================

async def refresh_store_menu(target, store):
    user_id = target.from_user.id
    status = "🟢 Открыт" if store["status"] == "working" else "🔴 Закрыт"
    remaining = max(0, int(store["cycle"] - (time.time() - store.get("last_cycle", 0))))
    minutes, seconds = divmod(remaining, 60)
    text = (
        f"🏬 МАГАЗИН 24/7\n━━━━━━━━━━━━━━\n"
        f"Статус: {status}\n"
        f"Уровень: {store['level']}/3\n\n"
        f"📦 Товар: {store['stock']} / {store['max_stock']} (Цена партии: {STOCK_PRICE:,}$)\n"
        f"💰 В кассе: {store['cashbox']:,}$\n"
        f"💵 Доход: {store['income']:,}$ / 1h\n"
        f"⏱ Цикл продаж: 1h\n"
        f"⏳ До следующего цикла: {minutes:02d}:{seconds:02d}"
    )
    if isinstance(target, types.CallbackQuery):
        await target.message.edit_text(text, reply_markup=store_main_kb(user_id))
    else:
        await target.answer(text, reply_markup=store_main_kb(user_id))

# ======================
# КОМАНДЫ
# ======================

@store_router.message(F.text.lower() == "купить магазин")
async def buy_store(message: types.Message):
    user_id = message.from_user.id
    async with async_session() as session:
        result = await session.execute(select(User).where(User.user_id == user_id))
        player = result.scalar_one()
        result = await session.execute(select(Business).where(Business.owner_id == user_id, Business.type == "store"))
        biz = result.scalar_one_or_none()
        if biz:
            await message.answer("⚠️ У вас уже есть магазин!")
            return
        if player.money < STORE_PRICE:
            await message.answer("🤡 Недостаточно денег")
            return
        player.money -= STORE_PRICE
        biz = Business(
            owner_id=user_id, type="store", level=0, status="closed",
            cycle=CYCLE_SECONDS, last_cycle=time.time(), income=0, items=0,
            max_items=UPGRADES_STORE[0]["max_stock"], total_earned=0, upgrades=0
        )
        session.add(player)
        session.add(biz)
        await session.commit()
        # 🔹 обновляем рейтинг сразу
        await update_user_rating(player.user_id)
    await message.answer("🏬 Магазин куплен! Используйте 'Мой магазин'")

@store_router.message(F.text.lower() == "продать магазин")
async def sell_store(message: types.Message):
    user_id = message.from_user.id
    async with async_session() as session:
        result = await session.execute(select(User).where(User.user_id == user_id))
        player = result.scalar_one()
        result = await session.execute(select(Business).where(Business.owner_id == user_id, Business.type == "store"))
        biz = result.scalar_one_or_none()
        if not biz:
            await message.answer("⚠️ У вас нет магазина!")
            return
        refund = int(STORE_PRICE * 0.75)
        player.money += refund
        if biz:
            await session.delete(biz)
        session.add(player)
        await session.commit()
        # 🔹 обновляем рейтинг сразу
        await update_user_rating(player.user_id)
    await message.answer(f"🏬 Магазин продан! Вы получили {refund:,}$")

@store_router.message(F.text.lower() == "мой магазин")
async def my_store(message: types.Message):
    user_id = message.from_user.id
    store = await get_store(user_id)
    if not store:
        await message.answer("⚠️ У вас нет магазина!")
        return
    await store_process_cycle(message.bot, user_id, store)
    await refresh_store_menu(message, store)

# ======================
# CALLBACKS
# ======================

@store_router.callback_query(F.data.startswith("store_"))
async def store_callbacks(call: types.CallbackQuery):
    if not await protect_owner(call):
        return
    user_id = call.from_user.id
    store = await get_store(user_id)
    async with async_session() as session:
        result = await session.execute(select(User).where(User.user_id == user_id))
        player = result.scalar_one()
    data = call.data

    if data.startswith("store_open_"):
        if store["status"] == "working":
            await call.answer("Магазин уже открыт!", show_alert=True)
            return
        if store["stock"] <= 0:
            await call.answer("❌ Нет товара", show_alert=True)
            return
        store["status"] = "working"
        store["last_cycle"] = time.time()
        await update_store(user_id, store)
        await call.answer("▶ Магазин открыт! Клиенты пошли 😎")
        await refresh_store_menu(call, store)

    elif data.startswith("store_buy_"):
        if store["stock"] >= store["max_stock"]:
            await call.answer("⚠️ Уже полный склад", show_alert=True)
            return
        if player.money < STOCK_PRICE:
            await call.answer("❌ Недостаточно средств", show_alert=True)
            return
        player.money -= STOCK_PRICE
        store["stock"] = store["max_stock"]
        async with async_session() as session:
            session.add(player)
            await update_store(user_id, store)
            await session.commit()
        await call.answer("📦 Товар закуплен!", show_alert=True)
        await refresh_store_menu(call, store)

    elif data.startswith("store_take_"):
        if store["cashbox"] <= 0:
            await call.answer("⚠️ Касса пуста!", show_alert=True)
            return
        player.biz_account += store["cashbox"]
        store["cashbox"] = 0
        async with async_session() as session:
            session.add(player)
            await update_store(user_id, store)
            await session.commit()
        await call.answer("💰 Деньги зачислены на бизнес счёт", show_alert=True)
        await refresh_store_menu(call, store)

    elif data.startswith("store_info_"):
        mention = await get_mention(user_id, call.from_user.first_name)
        upgrade = UPGRADES_STORE[min(store['level'], 3)]
        text = (
            "📊 СТАТУС МАГАЗИНА\n━━━━━━━━━━━━━━\n"
            f"👤 Владелец: {mention}\n"
            f"🏬 Тип: Магазин 24/7\n"
            f"📈 Уровень: {store['level']}/3\n"
            f"📦 Товар: {store['stock']} / {upgrade['max_stock']}\n"
            f"💰 В кассе: {store['cashbox']:,}$\n"
            f"💵 Доход: {upgrade['income']:,}$ / 1h\n\n"
            f"📊 Всего заработано: {store['total_earned']:,}$\n"
            f"⬆ Улучшений: {store['upgrades']}/3"
        )
        await call.message.edit_text(text, reply_markup=store_back_kb(user_id))

    elif data.startswith("store_back_"):
        await refresh_store_menu(call, store)

    elif data.startswith("store_upgrades_") or data.startswith("store_upgrade_"):
        level = store["level"]
        if data.startswith("store_upgrade_"):
            if level >= 3:
                await call.answer("⚠️ Максимальный уровень", show_alert=True)
                return
            price = UPGRADES_STORE[level + 1]["price"]
            if player.money < price:
                await call.answer("❌ Недостаточно денег", show_alert=True)
                return
            player.money -= price
            store["level"] += 1
            store["upgrades"] += 1
            upgrade = UPGRADES_STORE[store["level"]]
            store["income"] = upgrade["income"]
            store["max_stock"] = upgrade["max_stock"]
            store["max_cash"] = upgrade["max_cash"]
            async with async_session() as session:
                session.add(player)
                await update_store(user_id, store)
                await session.commit()
            await call.answer("⬆ Магазин улучшен!", show_alert=True)
            level = store["level"]
        if level >= 3:
            text = "✅ Максимальный уровень!"
        else:
            next_upgrade = UPGRADES_STORE[level + 1]
            text = (
                f"⬆ УЛУЧШЕНИЯ МАГАЗИНА {level+1}/3\n"
                "━━━━━━━━━━━━━━\n"
                f"💵 Доход: {next_upgrade['income']:,}$\n"
                f"📦 Склад: {next_upgrade['max_stock']}\n"
                f"💰 Касса: {next_upgrade['max_cash']:,}$\n\n"
                f"Следующее улучшение:\n💰 Цена: {next_upgrade['price']:,}$\n"
                f"Уровень {level+2}"
            )
        await call.message.edit_text(text, reply_markup=store_upgrades_kb(user_id, store))
