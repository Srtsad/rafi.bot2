import re
from datetime import datetime, timedelta

from aiogram import Router, types
from aiogram.filters import Command
from sqlalchemy import select

from database.models import async_session, User

panel_router = Router()

# =========================
# НАСТРОЙКИ
# =========================

OWNER_ID = 852666681
admins = {OWNER_ID}

PROMOCODES = {}

# =========================
# ПРОВЕРКА АДМИНА
# =========================

def is_admin(user_id: int):
    return user_id in admins


# =========================
# ПАРСИНГ ВРЕМЕНИ
# =========================

def parse_time(time_str: str):

    match = re.match(r"(\d+)([mhd])", time_str)

    if not match:
        return None

    value = int(match.group(1))
    unit = match.group(2)

    if unit == "m":
        return timedelta(minutes=value)

    if unit == "h":
        return timedelta(hours=value)

    if unit == "d":
        return timedelta(days=value)


# =========================
# ВЫДАТЬ ДЕНЬГИ
# =========================

@panel_router.message(Command("выдать"))
async def give_money(message: types.Message):

    if not is_admin(message.from_user.id):
        return

    args = message.text.split()

    if message.reply_to_message:

        if len(args) < 2:
            return await message.answer("❌ Формат: /выдать сумма")

        user_id = message.reply_to_message.from_user.id
        amount = int(args[1])

    else:

        if len(args) < 3:
            return await message.answer("❌ Формат: /выдать id сумма")

        user_id = int(args[1])
        amount = int(args[2])

    async with async_session() as session:

        result = await session.execute(
            select(User).where(User.user_id == user_id)
        )

        user = result.scalar_one_or_none()

        if not user:
            return await message.answer("❌ Пользователь не найден")

        user.money += amount
        await session.commit()

    await message.answer(f"✅ Выдано {amount}💰")


# =========================
# ЗАБРАТЬ ДЕНЬГИ
# =========================

@panel_router.message(Command("забрать"))
async def take_money(message: types.Message):

    if not is_admin(message.from_user.id):
        return

    args = message.text.split()

    if message.reply_to_message:

        if len(args) < 2:
            return await message.answer("❌ Формат: /забрать сумма")

        user_id = message.reply_to_message.from_user.id
        amount = int(args[1])

    else:

        if len(args) < 3:
            return await message.answer("❌ Формат: /забрать id сумма")

        user_id = int(args[1])
        amount = int(args[2])

    async with async_session() as session:

        result = await session.execute(
            select(User).where(User.user_id == user_id)
        )

        user = result.scalar_one_or_none()

        if not user:
            return await message.answer("❌ Пользователь не найден")

        user.money = max(0, user.money - amount)

        await session.commit()

    await message.answer(f"❌ Забрано {amount}💰")


# =========================
# СОЗДАТЬ ПРОМО
# =========================

@panel_router.message(Command("промо"))
async def create_promo(message: types.Message):

    if not is_admin(message.from_user.id):
        return

    args = message.text.split()

    if len(args) < 4:
        return await message.answer(
            "❌ Формат:\n"
            "/промо #название сумма время\n\n"
            "Пример:\n"
            "/промо #тест 10000 5h"
        )

    code = args[1].replace("#", "").upper()
    money = int(args[2])
    time = args[3]

    delta = parse_time(time)

    if not delta:
        return await message.answer("❌ Неверный формат времени")

    expires = datetime.now() + delta

    PROMOCODES[code] = {
        "money": money,
        "expires": expires,
        "users": []
    }

    await message.answer(
        f"✅ Промокод создан\n\n"
        f"Код: #{code}\n"
        f"💰 Деньги: {money}\n"
        f"⏳ Работает: {time}"
    )


# =========================
# СПИСОК ПРОМО
# =========================

@panel_router.message(Command("промокоды"))
async def promo_list(message: types.Message):

    if not is_admin(message.from_user.id):
        return

    if not PROMOCODES:
        return await message.answer("❌ Промокодов нет")

    text = "🎁 Активные промокоды:\n\n"

    for code, data in PROMOCODES.items():

        remaining = data["expires"] - datetime.now()

        text += (
            f"#{code}\n"
            f"💰 {data['money']}\n"
            f"⏳ осталось {remaining}\n\n"
        )

    await message.answer(text)


# =========================
# АКТИВАЦИЯ ПРОМО
# =========================

@panel_router.message(lambda m: m.text and m.text.startswith("#"))
async def activate_promo(message: types.Message):

    code = message.text[1:].upper()

    if code not in PROMOCODES:
        return

    promo = PROMOCODES[code]

    if datetime.now() > promo["expires"]:

        del PROMOCODES[code]
        return await message.answer("❌ Промокод закончился")

    user_id = message.from_user.id

    if user_id in promo["users"]:
        return await message.answer("❌ Ты уже активировал этот промокод")

    async with async_session() as session:

        result = await session.execute(
            select(User).where(User.user_id == user_id)
        )

        user = result.scalar_one_or_none()

        if not user:
            return await message.answer("❌ Сначала зарегистрируйся")

        user.money += promo["money"]
        await session.commit()

    promo["users"].append(user_id)

    await message.answer(
        f"🎉 Промокод активирован!\n"
        f"+{promo['money']}💰"
    )

# =========================
# РАССЫЛКА
# =========================

@panel_router.message(Command("рассылка"))
async def broadcast(message: types.Message):

    if not is_admin(message.from_user.id):
        return

    text = message.text.replace("/рассылка", "").strip()

    if not text:
        return await message.answer("❌ Укажи текст рассылки\nПример: /рассылка Привет!")

    sent = 0
    failed = 0

    async with async_session() as session:

        result = await session.execute(select(User))
        users = result.scalars().all()

    for user in users:
        try:
            await message.bot.send_message(user.user_id, text)
            sent += 1
        except:
            failed += 1

    await message.answer(
        f"📢 Рассылка завершена\n\n"
        f"✅ Отправлено: {sent}\n"
        f"❌ Ошибки: {failed}"
    )
