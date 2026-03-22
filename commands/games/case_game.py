from aiogram import Router, F, types
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, CallbackQuery
from datetime import datetime
import random
from sqlalchemy import select
from database.models import async_session, User

case_router = Router()

# =========================
# Настройки
# =========================
MAX_MULTIPLIER = 1.1       # основной выигрыш максимум +10% ставки
CASE_COUNT = 6             # всего кейсов
COOLDOWN = 10              # сек

last_played = {}
user_cases = {}

# Эмодзи
CASE_EMOJIS = ["🎁", "💎", "🪙", "💵", "🔮", "🧧"]
KPR = "⌛"
SDSD = "💰"
KHR = "✨"
WOWO = "💎"
DFY = "🎲"
DFR = "🏆"
KESE = "🎉"

# =========================
# Команда кейс
# =========================
@case_router.message(F.text.lower().startswith("кейс"))
async def case_game(message: types.Message):
    user_id = message.from_user.id

    # cooldown
    now = datetime.utcnow()
    if user_id in last_played:
        delta = (now - last_played[user_id]).total_seconds()
        if delta < COOLDOWN:
            await message.reply(f"{KPR} Подожди {int(COOLDOWN - delta)} сек перед следующим кейсом.")
            return
    last_played[user_id] = now

    # проверка ставки
    args = message.text.split()
    if len(args) < 2:
        await message.reply("😒 Укажи ставку: кейс (сумма)")
        return
    try:
        stake = int(args[1])
        if stake <= 0:
            raise ValueError
    except ValueError:
        await message.reply("🫠 Ставка должна быть положительным числом.")
        return

    # получаем пользователя
    async with async_session() as session:
        async with session.begin():
            result = await session.execute(select(User).where(User.user_id == user_id))
            user = result.scalar_one_or_none()
            if not user:
                await message.reply("😞 Сначала зарегистрируйся!")
                return
            if user.money < stake:
                await message.reply("😉 У тебя недостаточно денег для ставки.")
                return
            user.money -= stake
        await session.commit()

    # генерируем кейсы
    cases = []
    for _ in range(CASE_COUNT):
        r = random.random()
        if r < 0.65:
            win = 0
            result_text = "😁 Пусто"
        elif r < 0.90:
            win = int(stake * random.uniform(0.05, 0.10))
            result_text = f"{SDSD} +{win:,}"
        elif r < 0.99:
            multiplier = round(random.uniform(0.8, MAX_MULTIPLIER), 2)
            win = int(stake * multiplier)
            result_text = f"{KHR} +{win:,}"
        else:
            multiplier = round(random.uniform(1.5, 2.0), 2)
            win = int(stake * multiplier)
            result_text = f"{WOWO} JACKPOT +{win:,}"
        cases.append({"result": result_text, "opened": False, "win": win})

    user_cases[user_id] = {"cases": cases, "stake": stake, "user_money": user.money, "total_win": 0}

    # кнопки в 2 ряда
    keyboard_rows = [
        [InlineKeyboardButton(text=f"{CASE_EMOJIS[i]} Кейс {i+1}", callback_data=f"open_case:{i}:{user_id}") for i in range(0, 3)],
        [InlineKeyboardButton(text=f"{CASE_EMOJIS[i]} Кейс {i+1}", callback_data=f"open_case:{i}:{user_id}") for i in range(3, 6)]
    ]
    kb = InlineKeyboardMarkup(inline_keyboard=keyboard_rows)

    await message.reply(
        f"🎰 **Выбери кейс для открытия!**\n\n"
        f"{DFY} Ставка: {stake:,}\n"
        f"{SDSD} Баланс: {user.money:,}",
        reply_markup=kb,
        parse_mode="Markdown"
    )

# =========================
# CALLBACK открытия кейса
# =========================
@case_router.callback_query(F.data.startswith("open_case"))
async def open_case_callback(query: CallbackQuery):
    _, case_index, user_id_str = query.data.split(":")
    case_index = int(case_index)
    user_id = int(user_id_str)

    if query.from_user.id != user_id:
        await query.answer("😉 Это не твой кейс!", show_alert=True)
        return

    if user_id not in user_cases:
        await query.answer("😶‍🌫️ Игра не найдена или уже закончена.", show_alert=True)
        return

    data = user_cases[user_id]
    cases = data["cases"]

    if cases[case_index]["opened"]:
        await query.answer("⚠️ Этот кейс уже открыт.", show_alert=True)
        return

    cases[case_index]["opened"] = True
    data["total_win"] += cases[case_index]["win"]

    # кнопки после открытия
    keyboard_rows = [
        [
            InlineKeyboardButton(
                text="✅ Открыт" if c["opened"] else f"{CASE_EMOJIS[i]} Кейс {i+1}",
                callback_data="noop" if c["opened"] else f"open_case:{i}:{user_id}"
            )
            for i, c in enumerate(cases[:3])
        ],
        [
            InlineKeyboardButton(
                text="✅ Открыт" if c["opened"] else f"{CASE_EMOJIS[i+3]} Кейс {i+4}",
                callback_data="noop" if c["opened"] else f"open_case:{i+3}:{user_id}"
            )
            for i, c in enumerate(cases[3:])
        ]
    ]
    kb = InlineKeyboardMarkup(inline_keyboard=keyboard_rows)

    # если все кейсы открыты
    if all(c["opened"] for c in cases):
        async with async_session() as session:
            async with session.begin():
                result = await session.execute(select(User).where(User.user_id == user_id))
                user = result.scalar_one_or_none()
                user.money += data["total_win"]
            await session.commit()

        await query.message.edit_text(
            f"{KESE} **Все кейсы открыты!**\n\n"
            + "\n".join([f"{CASE_EMOJIS[i]} Кейс {i+1}: {c['result']}" for i, c in enumerate(cases)])
            + f"\n\n{DFR} Итог: +{data['total_win']:,}"
            + f"\n{SDSD} Баланс: {user.money:,}",
            reply_markup=None,
            parse_mode="Markdown"
        )
        del user_cases[user_id]
    else:
        await query.message.edit_text(
            f"🎰 **Выбери следующий кейс!**\n\n"
            + "\n".join([f"{CASE_EMOJIS[i]} Кейс {i+1}: {c['result'] if c['opened'] else '❔'}" for i, c in enumerate(cases)])
            + f"\n\n{SDSD} Выигрыш: {data['total_win']:,}\n{WOWO} Баланс: {data['user_money']:,}",
            reply_markup=kb,
            parse_mode="Markdown"
        )

    await query.answer("✅ Кейс открыт!")
