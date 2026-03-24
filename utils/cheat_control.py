import random
from aiogram import Router, F
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import StatesGroup, State
from utils.helpers import get_player, get_mention

router = Router()

# =========================
# СТРУКТУРА:
# user_id: {
#   mode,
#   remaining,
#   sum_remaining,
#   last_bet
# }
# =========================
cheat_modes = {}

# режим для ВСЕХ
global_cheat = {
    "mode": "normal",
    "remaining": 0,
    "sum_remaining": 0
}

# =========================
# FSM
# =========================
class CheatStates(StatesGroup):
    waiting_for_user_id = State()
    waiting_for_choice = State()
    waiting_for_value = State()

# =========================
# /подкрутка
# =========================
@router.message(F.text == "/подкрутка")
async def start_cheat(message, state: FSMContext):
    kb = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="🎯 По игроку", callback_data="target_user"),
                InlineKeyboardButton(text="🌍 Для всех", callback_data="target_all"),
            ]
        ]
    )
    await message.answer("Выбери режим:", reply_markup=kb)

# =========================
# ВЫБОР: игрок или все
# =========================
@router.callback_query(F.data == "target_user")
async def target_user(query, state: FSMContext):
    await query.message.answer("Введите ID игрока:")
    await state.set_state(CheatStates.waiting_for_user_id)
    await query.answer()

@router.callback_query(F.data == "target_all")
async def target_all(query, state: FSMContext):
    await state.update_data(target_id="all")
    await show_modes(query.message)
    await state.set_state(CheatStates.waiting_for_choice)
    await query.answer()

# =========================
# ВВОД ID
# =========================
@router.message(CheatStates.waiting_for_user_id)
async def get_user_id(message, state: FSMContext):
    try:
        target_id = int(message.text)
    except:
        await message.answer("❌ Некорректный ID")
        return

    player = await get_player(target_id)
    if not player:
        await message.answer("❌ Игрок не найден")
        return

    await state.update_data(target_id=target_id)

    mention = await get_mention(player.user_id, player.nickname or "Игрок")
    await show_modes(message, mention)

    await state.set_state(CheatStates.waiting_for_choice)

# =========================
# КНОПКИ РЕЖИМОВ
# =========================
async def show_modes(message, mention_text="игрока"):
    kb = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="📉 Кол-во сливов", callback_data="choice_count"),
                InlineKeyboardButton(text="💰 Сумма сливов", callback_data="choice_sum"),
            ],
            [
                InlineKeyboardButton(text="🧠 Умный слив", callback_data="smart_mode"),
            ],
            [
                InlineKeyboardButton(text="♻️ Дефолт", callback_data="cheat_normal")
            ]
        ]
    )

    await message.answer(f"Выбери режим для {mention_text}:", reply_markup=kb)

# =========================
# ВЫБОР РЕЖИМА
# =========================
@router.callback_query(F.data.startswith("choice_"))
async def choose_mode(query, state: FSMContext):
    mode = query.data.split("_")[1]

    await state.update_data(choice=mode)

    if mode == "count":
        await query.message.answer("Введите количество проигрышей:")
    else:
        await query.message.answer("Введите сумму проигрыша:")

    await state.set_state(CheatStates.waiting_for_value)
    await query.answer()

# =========================
# УМНЫЙ СЛИВ
# =========================
@router.callback_query(F.data == "smart_mode")
async def smart_mode(query, state: FSMContext):
    data = await state.get_data()
    target = data.get("target_id")

    cheat_data = {
        "mode": "smart",
        "remaining": 0,
        "sum_remaining": 0,
        "last_bet": 0
    }

    if target == "all":
        global global_cheat
        global_cheat = cheat_data
    else:
        cheat_modes[target] = cheat_data

    await query.message.edit_text("🧠 Умный слив включен")
    await state.clear()
    await query.answer()

# =========================
# ДЕФОЛТ
# =========================
@router.callback_query(F.data == "cheat_normal")
async def cheat_normal(query, state: FSMContext):
    data = await state.get_data()
    target = data.get("target_id")

    if target == "all":
        global global_cheat
        global_cheat = {"mode": "normal", "remaining": 0, "sum_remaining": 0}
    else:
        cheat_modes[target] = {"mode": "normal", "remaining": 0, "sum_remaining": 0}

    await query.message.edit_text("✅ Подкрутка отключена")
    await state.clear()
    await query.answer()

# =========================
# ВВОД ЗНАЧЕНИЯ
# =========================
@router.message(CheatStates.waiting_for_value)
async def set_value(message, state: FSMContext):
    data = await state.get_data()
    target = data.get("target_id")
    choice = data.get("choice")

    try:
        value = int(message.text)
        if value <= 0:
            raise ValueError
    except:
        await message.answer("❌ Введите число больше 0")
        return

    cheat_data = {
        "mode": "lose_only" if choice == "count" else "sum_only",
        "remaining": value if choice == "count" else 0,
        "sum_remaining": value if choice == "sum" else 0,
        "last_bet": 0
    }

    if target == "all":
        global global_cheat
        global_cheat = cheat_data
    else:
        cheat_modes[target] = cheat_data

    await message.answer("✅ Подкрутка применена")
    await state.clear()

# =========================
# СПИСОК
# =========================
@router.message(F.text == "/подкрут список")
async def cheat_list(message):
    text = "📉 Подкрутка:\n\n"

    if global_cheat["mode"] != "normal":
        text += f"🌍 ВСЕ: {global_cheat['mode']}\n"

    for uid, data in cheat_modes.items():
        if data["mode"] != "normal":
            text += f"ID {uid}: {data['mode']}\n"

    await message.answer(text)

# =========================
# ПРИМЕНЕНИЕ
# =========================
def apply_cheat(user_id: int, result: int, bet: int) -> int:
    data = cheat_modes.get(user_id) or global_cheat

    if data["mode"] == "normal":
        return result

    # =========================
    # УМНЫЙ СЛИВ
    # =========================
    if data["mode"] == "smart":
        last_bet = data.get("last_bet", 0)

        # если ставка выросла — сливаем
        if bet > last_bet and bet >= 2000:
            data["last_bet"] = bet
            return random.choice([1, 2, 3])  # проигрыш

        # если ставка меньше — даем выиграть
        if bet <= last_bet:
            data["last_bet"] = bet
            return random.choice([4, 5, 6])

        data["last_bet"] = bet
        return result

    # =========================
    # ПО КОЛ-ВУ
    # =========================
    if data["mode"] == "lose_only":
        if data["remaining"] > 0:
            data["remaining"] -= 1
            return random.choice([1, 2, 3])

    # =========================
    # ПО СУММЕ
    # =========================
    if data["mode"] == "sum_only":
        if data["sum_remaining"] > 0:
            data["sum_remaining"] -= bet
            return random.choice([1, 2, 3])

    return result
