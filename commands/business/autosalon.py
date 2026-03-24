# Файл: commands/business/autosalon.py

import time
import asyncio
from random import randint
from aiogram import Router, types, F
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from sqlalchemy import select
from database.models import async_session, User, Business
from utils.helpers import get_mention, get_player, save_player
from utils.rating import update_user_rating
autosalon_router = Router()

AUTOSALON_PRICE = 400_000_000
CARS_PRICE = 10_000_000
CYCLE_SECONDS = 3600  # 1 час

UPGRADES_AUTOSALON = [
    {"level": 0, "income": 800_000, "max_cars": 5, "max_cash": 4_000_000, "price": 0},
    {"level": 1, "income": 1_500_000, "max_cars": 10, "max_cash": 7_050_000, "price": 70_000_000},
    {"level": 2, "income": 1_900_000, "max_cars": 20, "max_cash": 15_000_000, "price": 130_000_000},
    {"level": 3, "income": 2_200_000, "max_cars": 40, "max_cash": 30_000_000, "price": 280_000_000},
]

# ======================
# БАЗА
# ======================

async def get_autosalon(user_id):
    async with async_session() as session:
        result = await session.execute(
            select(Business).where(Business.owner_id == user_id, Business.type == "autosalon")
        )
        biz = result.scalar_one_or_none()
        if not biz:
            return None

        level = biz.level
        upgrade = UPGRADES_AUTOSALON[min(level, 3)]

        return {
            "owned": True,
            "status": "working" if biz.status == "working" else "stopped",
            "level": level,
            "cars": biz.items,
            "income": upgrade["income"],
            "cycle": biz.cycle,
            "last_cycle": biz.last_cycle,
            "cashbox": biz.income,
            "total_earned": biz.total_earned,
            "upgrades": biz.upgrades,
            "max_cars": upgrade["max_cars"],
            "max_cash": upgrade["max_cash"]
        }

async def update_autosalon(user_id, autosalon):
    async with async_session() as session:
        result = await session.execute(
            select(Business).where(Business.owner_id == user_id, Business.type == "autosalon")
        )
        biz = result.scalar_one()
        biz.status = "working" if autosalon["status"] == "working" else "stopped"
        biz.level = autosalon["level"]
        biz.items = autosalon["cars"]
        biz.income = autosalon["cashbox"]
        biz.last_cycle = autosalon["last_cycle"]
        biz.total_earned = autosalon["total_earned"]
        biz.upgrades = autosalon["upgrades"]
        await session.commit()

# ======================
# КНОПКИ
# ======================

def main_kb(user_id):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="▶ Открыть салон", callback_data=f"autosalon_open_{user_id}")],
        [InlineKeyboardButton(text="🚗 Закупить машины", callback_data=f"autosalon_buycars_{user_id}")],
        [InlineKeyboardButton(text="💰 Забрать выручку", callback_data=f"autosalon_take_{user_id}")],
        [InlineKeyboardButton(text="📊 Информация", callback_data=f"autosalon_info_{user_id}")],
        [InlineKeyboardButton(text="⬆ Улучшения", callback_data=f"autosalon_upgrades_{user_id}")]
    ])

def back_kb(user_id):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="⬅ Назад", callback_data=f"autosalon_back_{user_id}")]
    ])

def upgrades_kb(autosalon, user_id):
    buttons = []
    if autosalon["level"] < 3:
        buttons.append([InlineKeyboardButton(text="⬆ Улучшить", callback_data=f"autosalon_upgrade_{user_id}")])
    buttons.append([InlineKeyboardButton(text="⬅ Назад", callback_data=f"autosalon_back_{user_id}")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)

# ======================
# ЦИКЛ ДОХОДА
# ======================

async def process_cycle(bot, user_id, autosalon):
    if autosalon["status"] != "working":
        return
    now = time.time()
    last = autosalon.get("last_cycle", now)
    cycles = int((now - last) // autosalon["cycle"])
    if cycles <= 0:
        return
    for _ in range(cycles):
        if autosalon["cars"] <= 0:
            autosalon["status"] = "stopped"
            await bot.send_message(user_id, "⚠️ Автосалон остановлен: нет машин!")
            break
        if autosalon["cashbox"] >= autosalon["max_cash"]:
            autosalon["status"] = "stopped"
            await bot.send_message(user_id, "💰 Касса автосалона заполнена!")
            break
        gain = randint(autosalon["income"]//2, autosalon["income"]*2)
        autosalon["cashbox"] += gain
        autosalon["total_earned"] += gain
        autosalon["cars"] -= 1
        if autosalon["cashbox"] > autosalon["max_cash"]:
            autosalon["cashbox"] = autosalon["max_cash"]
    autosalon["last_cycle"] = now
    await update_autosalon(user_id, autosalon)

async def autosalon_background_worker(bot):
    while True:
        async with async_session() as session:
            result = await session.execute(select(Business).where(Business.type == "autosalon"))
            autosalons = result.scalars().all()
        for biz in autosalons:
            autosalon = await get_autosalon(biz.owner_id)
            if autosalon:
                await process_cycle(bot, biz.owner_id, autosalon)
        await asyncio.sleep(60)

@autosalon_router.startup()
async def start_autosalon_background(bot):
    asyncio.create_task(autosalon_background_worker(bot))

# ======================
# ОБНОВЛЕНИЕ МЕНЮ
# ======================

async def refresh_menu_target(target, autosalon):
    user_id = target.from_user.id
    status = "🟢 Открыт" if autosalon["status"] == "working" else "🔴 Закрыт"
    remaining = max(0, int(autosalon["cycle"] - (time.time() - autosalon.get("last_cycle", 0))))
    minutes, seconds = divmod(remaining, 60)
    text = (
        f"🚗 АВТОСАЛОН\n━━━━━━━━━━━━━━\n"
        f"Статус: {status}\n"
        f"Уровень: {autosalon['level']}/3\n\n"
        f"🚙 Машины: {autosalon['cars']} / {autosalon['max_cars']} (Цена партии: {CARS_PRICE:,}$)\n"
        f"💰 В кассе: {autosalon['cashbox']:,}$\n"
        f"💵 Доход: {autosalon['income']:,}$ / 1h\n"
        f"⏱ Цикл дохода: 1h\n"
        f"⏳ До следующего цикла: {minutes:02d}:{seconds:02d}"
    )
    if isinstance(target, types.CallbackQuery):
        await target.message.edit_text(text, reply_markup=main_kb(user_id))
    else:
        await target.answer(text, reply_markup=main_kb(user_id))

# ======================
# КОМАНДЫ
# ======================

@autosalon_router.message(F.text.lower() == "купить автосалон")
async def buy_autosalon(message: types.Message):
    user_id = message.from_user.id
    async with async_session() as session:
        result = await session.execute(select(User).where(User.user_id == user_id))
        player = result.scalar_one()
        result = await session.execute(select(Business).where(Business.owner_id == user_id, Business.type == "autosalon"))
        biz = result.scalar_one_or_none()
        if biz:
            await message.answer("⚠️ У вас уже есть автосалон!")
            return
        if player.money < AUTOSALON_PRICE:
            await message.answer("❌ Недостаточно денег")
            return
        player.money -= AUTOSALON_PRICE
        biz = Business(
            owner_id=user_id, type="autosalon", level=0, status="closed",
            cycle=CYCLE_SECONDS, last_cycle=time.time(), income=0, items=0,
            total_earned=0, upgrades=0
        )
        session.add(biz)
        await session.commit()
        # 🔹 обновляем рейтинг сразу
        await update_user_rating(player.user_id)
    await message.answer("🚗 Автосалон куплен! Используйте 'Мой автосалон'")

@autosalon_router.message(F.text.lower() == "мой автосалон")
async def my_autosalon(message: types.Message):
    user_id = message.from_user.id
    autosalon = await get_autosalon(user_id)
    if not autosalon:
        await message.answer("⚠️ У вас нет автосалона!")
        return
    await process_cycle(message.bot, user_id, autosalon)
    await refresh_menu_target(message, autosalon)

@autosalon_router.message(F.text.lower() == "продать автосалон")
async def sell_autosalon(message: types.Message):
    user_id = message.from_user.id
    async with async_session() as session:
        result = await session.execute(select(User).where(User.user_id == user_id))
        player = result.scalar_one()
        result = await session.execute(select(Business).where(Business.owner_id == user_id, Business.type == "autosalon"))
        biz = result.scalar_one_or_none()
        if not biz:
            await message.answer("⚠️ У вас нет автосалона!")
            return
        refund = int(AUTOSALON_PRICE * 0.75)
        player.money += refund
        if biz:
            await session.delete(biz)
        await session.commit()
        # 🔹 обновляем рейтинг сразу
        await update_user_rating(player.user_id)
    await message.answer(f"🚗 Автосалон продан! Вы получили {refund:,}$")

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

@autosalon_router.callback_query(F.data.startswith("autosalon_"))
async def autosalon_callbacks(call: types.CallbackQuery):
    if not await protect_owner(call):
        return
    user_id = call.from_user.id
    autosalon = await get_autosalon(user_id)
    data = call.data
    async with async_session() as session:
        result = await session.execute(select(User).where(User.user_id == user_id))
        player = result.scalar_one()

    if data.startswith("autosalon_open_"):
        if autosalon["status"] == "working":
            await call.answer("Салон уже открыт!", show_alert=True)
            return
        if autosalon["cars"] <= 0:
            await call.answer("❌ Нет машин для продажи", show_alert=True)
            return
        autosalon["status"] = "working"
        autosalon["last_cycle"] = time.time()
        await update_autosalon(user_id, autosalon)
        await call.answer("▶ Салон открыт! Клиенты заходят 😎")
        await refresh_menu_target(call, autosalon)

    elif data.startswith("autosalon_buycars_"):
        if autosalon["cars"] >= autosalon["max_cars"]:
            await call.answer("⚠️ Уже полный склад машин", show_alert=True)
            return
        if player.money < CARS_PRICE:
            await call.answer("❌ Недостаточно денег", show_alert=True)
            return
        player.money -= CARS_PRICE
        autosalon["cars"] = autosalon["max_cars"]
        async with async_session() as session:
            session.add(player)
            await update_autosalon(user_id, autosalon)
            await session.commit()
        await call.answer("🚗 Машины закуплены!", show_alert=True)
        await refresh_menu_target(call, autosalon)

    elif data.startswith("autosalon_take_"):
        if autosalon["cashbox"] <= 0:
            await call.answer("⚠️ Касса пустая!", show_alert=True)
            return
        player.biz_account += autosalon["cashbox"]
        autosalon["cashbox"] = 0
        async with async_session() as session:
            session.add(player)
            await update_autosalon(user_id, autosalon)
            await session.commit()
        await call.answer("💰 Деньги зачислены на бизнес счёт", show_alert=True)
        await refresh_menu_target(call, autosalon)

    elif data.startswith("autosalon_info_"):
        mention = await get_mention(user_id, call.from_user.first_name)
        upgrade = UPGRADES_AUTOSALON[min(autosalon['level'], 3)]
        text = (
            "📊 СТАТУС АВТОСАЛОНА\n━━━━━━━━━━━━━━\n"
            f"👤 Владелец: {mention}\n"
            f"🚗 Тип: Автосалон\n"
            f"📈 Уровень: {autosalon['level']}/3\n"
            f"🚙 Машины: {autosalon['cars']} / {upgrade['max_cars']}\n"
            f"💰 В кассе: {autosalon['cashbox']:,}$\n"
            f"💵 Доход: {upgrade['income']:,}$ / 1h\n\n"
            f"📊 Всего заработано: {autosalon['total_earned']:,}$\n"
            f"⬆ Улучшений: {autosalon['upgrades']}/3"
        )
        await call.message.edit_text(text, reply_markup=back_kb(user_id))

    elif data.startswith("autosalon_back_"):
        await refresh_menu_target(call, autosalon)

    elif data.startswith("autosalon_upgrades_") or data.startswith("autosalon_upgrade_"):
        level = autosalon["level"]
        if data.startswith("autosalon_upgrade_"):
            if level >= 3:
                await call.answer("⚠️ Максимальный уровень", show_alert=True)
                return
            price = UPGRADES_AUTOSALON[level + 1]["price"]
            if player.money < price:
                await call.answer("❌ Недостаточно денег", show_alert=True)
                return
            player.money -= price
            autosalon["level"] += 1
            autosalon["upgrades"] += 1
            upgrade = UPGRADES_AUTOSALON[autosalon["level"]]
            autosalon["income"] = upgrade["income"]
            autosalon["max_cars"] = upgrade["max_cars"]
            autosalon["max_cash"] = upgrade["max_cash"]
            async with async_session() as session:
                session.add(player)
                await update_autosalon(user_id, autosalon)
                await session.commit()
            await call.answer("⬆ Автосалон улучшен!", show_alert=True)
            level = autosalon["level"]

        if level >= 3:
            text = "✅ Максимальный уровень!"
        else:
            next_upgrade = UPGRADES_AUTOSALON[level + 1]
            text = (
                f"⬆ УЛУЧШЕНИЯ АВТОСАЛОНА {level+1}/3\n"
                "━━━━━━━━━━━━━━\n"
                f"💵 Доход: {next_upgrade['income']:,}$\n"
                f"🚙 Склад: {next_upgrade['max_cars']}\n"
                f"💰 Касса: {next_upgrade['max_cash']:,}$\n\n"
                f"Следующее улучшение:\n💰 Цена: {next_upgrade['price']:,}$\n"
                f"Уровень {level+2}"
            )
        await call.message.edit_text(text, reply_markup=upgrades_kb(autosalon, user_id))