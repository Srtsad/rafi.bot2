import random
from datetime import datetime
from aiogram import Router, F, types
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, CallbackQuery
from sqlalchemy import select
from database.models import async_session, User
from utils import emoji

router = Router()

# =========================
# НАСТРОЙКИ
# =========================

COOLDOWN_DEFAULT = 1   # минута после забора
COOLDOWN_BOMB = 10     # 10 минут после мины
MIN_REWARD = 50_000
MAX_REWARD = 500_000
MEGA_REWARD = 2_000_000
MEGA_CHANCE = 10  # 1 к 10 шанс найти мега-клад

# игры
active_games = {}      # user_id -> game
user_cooldowns = {}    # user_id -> timestamp

# =========================
# УТИЛИТЫ
# =========================

def get_mention(user: types.User):
    return f"<a href='tg://user?id={user.id}'>{user.first_name}</a>"

def generate_field():
    """
    Создаем поле 3x3:
    - 3 мины
    - 2 пустые клетки
    - остальное деньги
    """
    field = ["money"] * 4 + ["bomb"] * 3 + ["empty"] * 2
    random.shuffle(field)
    return field

def build_keyboard(game):
    buttons = []
    field = game["field"]

    for i in range(9):
        if i in game["opened"]:
            if field[i] == "bomb":
                text = "💣"
            elif field[i] == "money":
                text = "💰"
            else:
                text = "⬜"
        else:
            text = "❓"

        buttons.append(
            InlineKeyboardButton(
                text=text,
                callback_data=f"dig_{i}"
            )
        )

    # делаем 3x3
    keyboard = [
        buttons[0:3],
        buttons[3:6],
        buttons[6:9],
        [InlineKeyboardButton(text="💼 Забрать", callback_data="dig_take")]
    ]

    return InlineKeyboardMarkup(inline_keyboard=keyboard)

# =========================
# СТАРТ ИГРЫ
# =========================

@router.message(F.text.lower() == "искать")
async def start_digger(message: types.Message):
    user_id = message.from_user.id
    now = datetime.utcnow().timestamp()

    # КД
    if user_id in user_cooldowns:
        remaining_seconds = int(user_cooldowns[user_id] - now)
        if remaining_seconds > 0:
            minutes = remaining_seconds // 60
            seconds = remaining_seconds % 60
            await message.reply(f"{emoji.kpr} Подожди {minutes} мин {seconds} сек.")
            return

    # уже играет
    if user_id in active_games:
        await message.reply("⚡ Ты уже ищешь!")
        return

    # создаем игру
    game = {
        "field": generate_field(),
        "opened": [],
        "reward": 0,
        "active": True
    }

    active_games[user_id] = game

    kb = build_keyboard(game)

    await message.answer(
        "🪙 Ты начал поиск сокровищ!\n\n"
        "Жми на кнопки и собирай деньги\n"
        "⚠️ Осторожно, есть мины и пустые клетки!",
        reply_markup=kb
    )

# =========================
# НАЖАТИЕ
# =========================

@router.callback_query(F.data.startswith("dig_"))
async def dig_handler(callback: CallbackQuery):
    user_id = callback.from_user.id
    now = datetime.utcnow().timestamp()

    if user_id not in active_games:
        await callback.answer("😶‍🌫️ Игра не найдена", show_alert=True)
        return

    game = active_games[user_id]

    if not game["active"]:
        await callback.answer("😒 Игра закончена")
        return

    data = callback.data

    # =========================
    # ЗАБРАТЬ
    # =========================

    if data == "dig_take":
        reward = game["reward"]

        if reward <= 0:
            await callback.answer("😶‍🌫️ Нечего забирать", show_alert=True)
            return

        async with async_session() as session:
            async with session.begin():
                result = await session.execute(
                    select(User).where(User.user_id == user_id)
                )
                user = result.scalar_one_or_none()

                if user:
                    user.money += reward

        mention = get_mention(callback.from_user)

        await callback.message.edit_text(
            f"{emoji.ka2} {mention} забрал\n"
            f"{emoji.sdsd} Выигрыш: <b>{reward:,}</b>",
            parse_mode="HTML"
        )

        # устанавливаем КД после забора
        user_cooldowns[user_id] = now + COOLDOWN_DEFAULT * 60

        game["active"] = False
        del active_games[user_id]

        await callback.answer("Забрал!")
        return

    # =========================
    # КОПАТЬ
    # =========================

    index = int(data.split("_")[1])

    if index in game["opened"]:
        await callback.answer("Уже открыто")
        return

    game["opened"].append(index)

    cell = game["field"][index]

    # 💣 минa
    if cell == "bomb":
        kb = build_keyboard(game)

        await callback.message.edit_text(
            "💣 Ты наткнулся на мину!\n"
            "😣 Ты потерял всё",
            reply_markup=kb
        )

        # КД после мины
        user_cooldowns[user_id] = now + COOLDOWN_BOMB * 60

        game["active"] = False
        del active_games[user_id]

        await callback.answer("БУМ 💥")
        return

    # ⬜ пусто
    if cell == "empty":
        kb = build_keyboard(game)
        await callback.message.edit_text(
            "⬜ Пустая ячейка, здесь ничего нет...",
            reply_markup=kb
        )
        await callback.answer("Пусто")
        return

    # 💰 выигрыш
    if cell == "money":
        # шанс на мега-клад
        if random.randint(1, MEGA_CHANCE) == 1:
            gain = MEGA_REWARD
            text = "🎉 МЕГА-КЛАД!"
        else:
            gain = random.randint(MIN_REWARD, MAX_REWARD)
            text = f"{emoji.kpr} Найдено: <b>{gain:,}</b>"

        game["reward"] += gain

        kb = build_keyboard(game)

        await callback.message.edit_text(
            f"{text}\n"
            f"{emoji.kese} Текущий выигрыш: <b>{game['reward']:,}</b>",
            reply_markup=kb,
            parse_mode="HTML"
        )

        await callback.answer("Нашёл!")
        return
