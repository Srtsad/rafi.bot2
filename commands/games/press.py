import asyncio
import random
from datetime import datetime
from aiogram import Router, F, types
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, CallbackQuery
from sqlalchemy import select
from database.models import async_session, User
from utils import emoji

pressr_router = Router()

# =========================
# НАСТРОЙКИ
# =========================

COOLDOWN = 1800  # 30 минут
REWARD_MIN = 500_000
REWARD_MAX = 10_000_000

active_games = {}     # chat_id -> игра
chat_cooldowns = {}   # chat_id -> timestamp

# =========================
# УТИЛИТЫ
# =========================

def get_mention(user: types.User):
    return f"<a href='tg://user?id={user.id}'>{user.first_name}</a>"

# =========================
# ФОНОВЫЙ ЗАПУСК КНОПКИ
# =========================

async def start_press_button(message: types.Message, chat_id: int):
    delay = random.randint(5, 20)
    await asyncio.sleep(delay)

    if chat_id not in active_games:
        return

    game = active_games[chat_id]
    if game["ended"]:
        return

    kb = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="🔥 ЖМИ!", callback_data=f"press_{chat_id}")]
        ]
    )

    msg = await message.answer("⚡ ЖМИ БЫСТРЕЕ!", reply_markup=kb)

    game["started"] = True
    game["message_id"] = msg.message_id


# =========================
# КОМАНДА "ЖМИ"
# =========================

@pressr_router.message(F.text.lower() == "жми")
async def press_game_start(message: types.Message):
    chat_id = message.chat.id

    # ❌ запрет ЛС
    if message.chat.type == "private":
        await message.answer("😒 Эта игра работает только в чатах")
        return

    now = datetime.utcnow().timestamp()

    # ⏳ КД ЧАТА
    if chat_id in chat_cooldowns:
        remaining = int(COOLDOWN - (now - chat_cooldowns[chat_id]))
        if remaining > 0:
            await message.reply(f"{emoji.kpr} Доступно через {remaining // 60} мин.")
            return

    # если уже идет игра
    if chat_id in active_games and not active_games[chat_id]["ended"]:
        await message.reply("🔥 Игра уже идет, жди кнопку!")
        return

    # создаем игру
    active_games[chat_id] = {
        "started": False,
        "ended": False
    }

    chat_cooldowns[chat_id] = now

    await message.answer("🧨 Готовься... кнопка появится в любой момент!")

    # 🔥 ВАЖНО: запускаем в фоне (НЕ блокируем!)
    asyncio.create_task(start_press_button(message, chat_id))


# =========================
# НАЖАТИЕ КНОПКИ
# =========================

@pressr_router.callback_query(F.data.startswith("press_"))
async def press_click(callback: CallbackQuery):
    try:
        chat_id = int(callback.data.split("_")[1])
    except:
        await callback.answer("Ошибка", show_alert=True)
        return

    user_id = callback.from_user.id

    # проверка игры
    if chat_id not in active_games:
        await callback.answer("😊 Игра не найдена", show_alert=True)
        return

    game = active_games[chat_id]

    if game["ended"]:
        await callback.answer("😉 Уже поздно")
        return

    if not game["started"]:
        await callback.answer("⏳ Рано!")
        return

    # 🔒 фикс: моментально закрываем
    game["ended"] = True

    reward = random.randint(REWARD_MIN, REWARD_MAX)

    # 💰 начисление
    async with async_session() as session:
        async with session.begin():
            result = await session.execute(
                select(User).where(User.user_id == user_id)
            )
            user = result.scalar_one_or_none()

            if not user:
                await callback.answer("😒 Ты не найден", show_alert=True)
                return

            user.money += reward

    # ❌ убираем кнопку
    try:
        await callback.message.edit_reply_markup(reply_markup=None)
    except:
        pass

    mention = get_mention(callback.from_user)

    await callback.message.answer(
        f"{emoji.dfr} {mention} нажал первым!\n"
        f"{emoji.sdsd} Выигрыш: <b>{reward:,}</b>",
        parse_mode="HTML"
    )

    await callback.answer("🎉 Ты выиграл!")

    # очистка
    del active_games[chat_id]
