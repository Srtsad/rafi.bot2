# Файл: commands/business/vapeshop.py

import time
import asyncio
from random import randint
from aiogram import Router, types, F
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from sqlalchemy import select
from database.models import async_session, User, Business
from utils.helpers import get_mention
from utils.rating import update_user_rating

vape_router = Router()

VAPE_PRICE = 8_000_000
STOCK_PRICE = 250_000
CYCLE_SECONDS = 3600  # 1 час

UPGRADES = [
    {"level": 0, "income": 25_000, "max_stock": 120, "max_cash": 60_000, "price": 0},
    {"level": 1, "income": 50_000, "max_stock": 220, "max_cash": 140_000, "price": 3_000_000},
    {"level": 2, "income": 85_000, "max_stock": 360, "max_cash": 300_000, "price": 7_000_000},
    {"level": 3, "income": 120_000, "max_stock": 600, "max_cash": 700_000, "price": 14_000_000},
]

# ======================
# БАЗА
# ======================

async def get_vape(user_id):
    async with async_session() as session:
        result = await session.execute(
            select(Business).where(Business.owner_id == user_id, Business.type == "vape")
        )
        biz = result.scalar_one_or_none()
        if not biz:
            return None

        level = biz.level
        upgrade = UPGRADES[min(level, 3)]

        return {
            "owned": True,
            "status": "working" if biz.status == "working" else "stopped",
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

async def update_vape(user_id, vape):
    async with async_session() as session:
        result = await session.execute(
            select(Business).where(Business.owner_id == user_id, Business.type == "vape")
        )
        biz = result.scalar_one()
        biz.status = "working" if vape["status"] == "working" else "closed"
        biz.level = vape["level"]
        biz.items = vape["stock"]
        biz.income = vape["cashbox"]
        biz.last_cycle = vape["last_cycle"]
        biz.total_earned = vape["total_earned"]
        biz.upgrades = vape["upgrades"]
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

def main_kb(user_id):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="▶ Открыть магазин", callback_data=f"vape_open_{user_id}")],
        [InlineKeyboardButton(text="🧪 Закупить жидкости", callback_data=f"vape_buy_{user_id}")],
        [InlineKeyboardButton(text="💰 Забрать выручку", callback_data=f"vape_take_{user_id}")],
        [InlineKeyboardButton(text="📊 Информация", callback_data=f"vape_info_{user_id}")],
        [InlineKeyboardButton(text="⬆ Улучшения", callback_data=f"vape_upgrades_{user_id}")]
    ])

def back_kb(user_id):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="⬅ Назад", callback_data=f"vape_back_{user_id}")]
    ])

def upgrades_kb(user_id, vape):
    buttons = []
    if vape["level"] < 3:
        buttons.append([InlineKeyboardButton(text="⬆ Улучшить", callback_data=f"vape_upgrade_{user_id}")])
    buttons.append([InlineKeyboardButton(text="⬅ Назад", callback_data=f"vape_back_{user_id}")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)

# ======================
# ЦИКЛ ПРОДАЖ
# ======================

async def process_cycle(bot, user_id, vape):
    if vape["status"] != "working":
        return
    now = time.time()
    last = vape.get("last_cycle", now)
    cycles = int((now - last) // vape["cycle"])
    if cycles <= 0:
        return
    for _ in range(cycles):
        if vape["stock"] <= 0:
            vape["status"] = "stopped"
            await bot.send_message(user_id, "⚠️ Магазин остановлен: закончились жидкости!")
            break
        if vape["cashbox"] >= vape["max_cash"]:
            vape["status"] = "stopped"
            await bot.send_message(user_id, "💰 Касса заполнена, работа приостановлена!")
            break
        gain = randint(vape["income"] // 2, vape["income"] * 2)
        vape["cashbox"] += gain
        vape["total_earned"] += gain
        vape["stock"] -= 1
        if vape["cashbox"] > vape["max_cash"]:
            vape["cashbox"] = vape["max_cash"]
    vape["last_cycle"] = now
    await update_vape(user_id, vape)

async def vape_background_worker(bot):
    while True:
        async with async_session() as session:
            result = await session.execute(select(Business).where(Business.type == "vape"))
            vapes = result.scalars().all()
        for biz in vapes:
            vape = await get_vape(biz.owner_id)
            if vape:
                await process_cycle(bot, biz.owner_id, vape)
        await asyncio.sleep(60)

@vape_router.startup()
async def start_vape_background(bot):
    asyncio.create_task(vape_background_worker(bot))

# ======================
# ОБНОВЛЕНИЕ МЕНЮ (универсальное)
# ======================

async def refresh_menu_target(target, vape):
    user_id = target.from_user.id
    status = "🟢 Открыт" if vape["status"] == "working" else "🔴 Закрыт"
    remaining = max(0, int(vape["cycle"] - (time.time() - vape.get("last_cycle", 0))))
    minutes, seconds = divmod(remaining, 60)
    text = (
        f"💨 ВЕЙП-ШОП «ПАРОХОД»\n━━━━━━━━━━━━━━\n"
        f"Статус: {status}\n"
        f"Уровень: {vape['level']}/3\n\n"
        f"🧪 Товар: {vape['stock']} / {vape['max_stock']} (Цена партии: {STOCK_PRICE:,}$)\n"
        f"💰 В кассе: {vape['cashbox']:,}$\n"
        f"💵 Доход: {vape['income']:,}$ / 1h\n"
        f"⏱ Цикл продаж: 1h\n"
        f"⏳ До следующего запуска: {minutes:02d}:{seconds:02d}"
    )
    if isinstance(target, types.CallbackQuery):
        await target.message.edit_text(text, reply_markup=main_kb(user_id))
    else:
        await target.answer(text, reply_markup=main_kb(user_id))

# ======================
# КОМАНДЫ
# ======================

@vape_router.message(F.text.lower() == "купить вейпшоп")
async def buy_vape(message: types.Message):
    user_id = message.from_user.id
    async with async_session() as session:
        result = await session.execute(select(User).where(User.user_id == user_id))
        player = result.scalar_one()
        result = await session.execute(select(Business).where(Business.owner_id == user_id, Business.type == "vape"))
        biz = result.scalar_one_or_none()
        if biz:
            await message.answer("⚠️ У вас уже есть вейпшоп!")
            return
        if player.money < VAPE_PRICE:
            await message.answer("🤡 Недостаточно денег")
            return
        player.money -= VAPE_PRICE
        biz = Business(
            owner_id=user_id, type="vape", level=0, status="closed",
            cycle=CYCLE_SECONDS, last_cycle=time.time(), income=0, items=0,
            max_items=UPGRADES[0]["max_stock"], total_earned=0, upgrades=0
        )
        session.add(biz)
        await session.commit()
        # 🔹 обновляем рейтинг сразу
        await update_user_rating(player.user_id)
    await message.answer("💨 Вейпшоп куплен! Используйте 'Мой вейпшоп'")

@vape_router.message(F.text.lower() == "мой вейпшоп")
async def my_vape(message: types.Message):
    user_id = message.from_user.id
    vape = await get_vape(user_id)
    if not vape:
        await message.answer("⚠️ У вас нет вейпшопа!")
        return
    await process_cycle(message.bot, user_id, vape)
    await refresh_menu_target(message, vape)

@vape_router.message(F.text.lower() == "продать вейпшоп")
async def sell_vape(message: types.Message):
    user_id = message.from_user.id
    async with async_session() as session:
        result = await session.execute(select(User).where(User.user_id == user_id))
        player = result.scalar_one()
        result = await session.execute(select(Business).where(Business.owner_id == user_id, Business.type == "vape"))
        biz = result.scalar_one_or_none()
        if not biz:
            await message.answer("⚠️ У вас нет вейпшопа!")
            return
        refund = int(VAPE_PRICE * 0.75)
        player.money += refund
        await session.delete(biz)
        await session.commit()
        # 🔹 обновляем рейтинг сразу
        await update_user_rating(player.user_id)
    await message.answer(f"💨 Вейпшоп продан! Вы получили {refund:,}$")

# ======================
# CALLBACKS
# ======================

@vape_router.callback_query(F.data.startswith("vape_"))
async def vape_callbacks(call: types.CallbackQuery):
    if not await protect_owner(call):
        return
    user_id = call.from_user.id
    vape = await get_vape(user_id)
    data = call.data
    async with async_session() as session:
        result = await session.execute(select(User).where(User.user_id == user_id))
        player = result.scalar_one()

    if data.startswith("vape_open_"):
        if vape["status"] == "working":
            await call.answer("Магазин уже открыт!", show_alert=True)
            return
        if vape["stock"] <= 0:
            await call.answer("❌ Нет жидкостей", show_alert=True)
            return
        vape["status"] = "working"
        vape["last_cycle"] = time.time()
        await update_vape(user_id, vape)
        await call.answer("▶ Магазин открыт! Клиенты пошли 😎")
        await refresh_menu_target(call, vape)

    elif data.startswith("vape_buy_"):
        if vape["stock"] >= vape["max_stock"]:
            await call.answer("⚠️ Уже полный склад", show_alert=True)
            return
        if player.money < STOCK_PRICE:
            await call.answer("🤡 Недостаточно средств", show_alert=True)
            return
        player.money -= STOCK_PRICE
        vape["stock"] = vape["max_stock"]
        async with async_session() as session:
            session.add(player)
            await update_vape(user_id, vape)
            await session.commit()
        await call.answer("🧪 Жидкости закуплены!", show_alert=True)
        await refresh_menu_target(call, vape)

    elif data.startswith("vape_take_"):
        if vape["cashbox"] <= 0:
            await call.answer("⚠️ Касса пуста!", show_alert=True)
            return
        player.biz_account += vape["cashbox"]
        vape["cashbox"] = 0
        async with async_session() as session:
            session.add(player)
            await update_vape(user_id, vape)
            await session.commit()
        await call.answer("💰 Деньги зачислены на бизнес счёт", show_alert=True)
        await refresh_menu_target(call, vape)

    elif data.startswith("vape_info_"):
        mention = await get_mention(user_id, call.from_user.first_name)
        upgrade = UPGRADES[min(vape['level'], 3)]
        text = (
            "📊 СТАТУС ВЕЙП-ШОПА\n━━━━━━━━━━━━━━\n"
            f"👤 Владелец: {mention}\n"
            f"🏪 Тип: Вейп-шоп\n"
            f"📈 Уровень: {vape['level']}/3\n"
            f"🧪 Товар: {vape['stock']} / {upgrade['max_stock']}\n"
            f"💰 В кассе: {vape['cashbox']:,}$\n"
            f"💵 Доход: {upgrade['income']:,}$ / 1h\n\n"
            f"📊 Всего заработано: {vape['total_earned']:,}$\n"
            f"⬆ Улучшений: {vape['upgrades']}/3"
        )
        await call.message.edit_text(text, reply_markup=back_kb(user_id))

    elif data.startswith("vape_back_"):
        await refresh_menu_target(call, vape)

    elif data.startswith("vape_upgrades_") or data.startswith("vape_upgrade_"):
        level = vape["level"]
        if data.startswith("vape_upgrade_"):
            if level >= 3:
                await call.answer("⚠️ Максимальный уровень", show_alert=True)
                return
            price = UPGRADES[level + 1]["price"]
            if player.money < price:
                await call.answer("🤡 Недостаточно денег", show_alert=True)
                return
            player.money -= price
            vape["level"] += 1
            vape["upgrades"] += 1
            upgrade = UPGRADES[vape["level"]]
            vape["income"] = upgrade["income"]
            vape["max_stock"] = upgrade["max_stock"]
            vape["max_cash"] = upgrade["max_cash"]
            async with async_session() as session:
                session.add(player)
                await update_vape(user_id, vape)
                await session.commit()
            await call.answer("⬆ Магазин улучшен!", show_alert=True)
            level = vape["level"]
        if level >= 3:
            text = "✅ Максимальный уровень!"
        else:
            next_upgrade = UPGRADES[level + 1]
            text = (
                f"⬆ УЛУЧШЕНИЯ «ПАРОХОД» {level+1}/3\n"
                "━━━━━━━━━━━━━━\n"
                f"💵 Доход: {next_upgrade['income']:,}$\n"
                f"📦 Склад: {next_upgrade['max_stock']}\n"
                f"💰 Касса: {next_upgrade['max_cash']:,}$\n\n"
                f"Следующее улучшение:\n💰 Цена: {next_upgrade['price']:,}$\n"
                f"Уровень {level+2}"
            )
        await call.message.edit_text(text, reply_markup=upgrades_kb(user_id, vape))