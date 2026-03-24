# utils/cheat_control.py
import random
from aiogram import Router, F
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import StatesGroup, State
from utils.helpers import get_player, get_mention

router = Router()

# Структура: user_id: {"mode": "lose_only"/"sum_only"/"win_only"/"normal", "remaining": X, "sum_remaining": Y}
cheat_modes = {}

# FSM состояния
class CheatStates(StatesGroup):
    waiting_for_user = State()
    waiting_for_choice = State()
    waiting_for_value = State()
    waiting_for_global_value = State()

# =========================
# /подкрутка
# =========================
@router.message(F.text == "/подкрутка")
async def start_cheat(message, state: FSMContext):
    kb = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="Для конкретного игрока", callback_data="single_player")],
            [InlineKeyboardButton(text="Для всех игроков", callback_data="all_players")]
        ]
    )
    await message.answer("Выберите режим подкрутки:", reply_markup=kb)
    await state.set_state(CheatStates.waiting_for_choice)

# =========================
# Выбор режима игрока или всех
# =========================
@router.callback_query(F.data.in_(["single_player", "all_players"]))
async def choose_target(query, state: FSMContext):
    if query.data == "single_player":
        await query.message.answer("Введите ID или юзернейм игрока:")
        await state.set_state(CheatStates.waiting_for_user)
    else:
        await query.message.answer("Введите количество проигрышей для всех игроков:")
        await state.set_state(CheatStates.waiting_for_global_value)
    await query.answer()

# =========================
# Ввод конкретного игрока
# =========================
@router.message(CheatStates.waiting_for_user)
async def get_user_input(message, state: FSMContext):
    text = message.text.strip()
    player = None
    if text.isdigit():
        player = await get_player(int(text), "Игрок", "")
    else:
        # поиск по юзернейму
        player = await get_player(text, "Игрок", "username")
    if not player:
        await message.answer("❌ Игрок не найден!")
        return

    await state.update_data(target_id=player.user_id)
    mention = await get_mention(player.user_id, player.nickname or "Игрок")
    kb = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton("Проигрыши (кол-во)", callback_data="choice_count"),
                InlineKeyboardButton("Проигрыши (сумма)", callback_data="choice_sum"),
                InlineKeyboardButton("Выигрыш (кол-во)", callback_data="choice_win_count"),
                InlineKeyboardButton("Выигрыш (сумма)", callback_data="choice_win_sum"),
                InlineKeyboardButton("Дефолт", callback_data="cheat_normal")
            ]
        ]
    )
    await message.answer(f"Выберите режим для {mention}:", reply_markup=kb)
    await state.set_state(CheatStates.waiting_for_choice)

# =========================
# Ввод для всех игроков
# =========================
@router.message(CheatStates.waiting_for_global_value)
async def set_global_value(message, state: FSMContext):
    try:
        value = int(message.text)
        if value <= 0:
            raise ValueError
    except ValueError:
        await message.answer("❌ Введите число больше 0")
        return
    cheat_modes["all"] = {"mode": "lose_only", "remaining": value, "sum_remaining": 0}
    await message.answer(f"✅ Все игроки будут проигрывать {value} раз подряд.")
    await state.clear()

# =========================
# Выбор режима конкретного игрока
# =========================
@router.callback_query(F.data.in_(["choice_count","choice_sum","choice_win_count","choice_win_sum","cheat_normal"]))
async def choose_mode(query, state: FSMContext):
    data = await state.get_data()
    user_id = data.get("target_id")

    if query.data == "choice_count":
        await query.message.answer("Введите количество проигрышей:")
        await state.update_data(choice="count")
        await state.set_state(CheatStates.waiting_for_value)
    elif query.data == "choice_sum":
        await query.message.answer("Введите сумму проигрыша:")
        await state.update_data(choice="sum")
        await state.set_state(CheatStates.waiting_for_value)
    elif query.data == "choice_win_count":
        await query.message.answer("Введите количество выигрышей:")
        await state.update_data(choice="win_count")
        await state.set_state(CheatStates.waiting_for_value)
    elif query.data == "choice_win_sum":
        await query.message.answer("Введите сумму выигрыша:")
        await state.update_data(choice="win_sum")
        await state.set_state(CheatStates.waiting_for_value)
    else:
        if user_id:
            cheat_modes[user_id] = {"mode": "normal", "remaining": 0, "sum_remaining": 0}
        await query.message.edit_text("✅ Подкрутка отключена.")
        await state.clear()
    await query.answer()

# =========================
# Ввод значения
# =========================
@router.message(CheatStates.waiting_for_value)
async def set_value(message, state: FSMContext):
    data = await state.get_data()
    user_id = data.get("target_id")
    choice = data.get("choice")

    try:
        value = int(message.text)
        if value <= 0:
            raise ValueError
    except ValueError:
        await message.answer("❌ Введите число больше 0")
        return

    if choice == "count":
        cheat_modes[user_id] = {"mode":"lose_only","remaining":value,"sum_remaining":0}
        await message.answer(f"✅ Игрок <code>{user_id}</code> проиграет {value} раз.")
    elif choice == "sum":
        cheat_modes[user_id] = {"mode":"sum_only","remaining":0,"sum_remaining":value}
        await message.answer(f"✅ Игрок <code>{user_id}</code> проиграет {value}$.")
    elif choice == "win_count":
        cheat_modes[user_id] = {"mode":"win_only","remaining":value,"sum_remaining":0}
        await message.answer(f"✅ Игрок <code>{user_id}</code> выиграет {value} раз.")
    elif choice == "win_sum":
        cheat_modes[user_id] = {"mode":"win_sum","remaining":0,"sum_remaining":value}
        await message.answer(f"✅ Игрок <code>{user_id}</code> выиграет {value}$.")
    await state.clear()

# =========================
# СПИСОК
# =========================
@router.message(F.text == "/подкрут список")
async def cheat_list(message):
    text = "📉 Список подкрутки:\n\n"
    found = False
    for uid, data in cheat_modes.items():
        if uid == "all":
            text += f"ВСЕ ИГРОКИ — осталось проиграть: {data['remaining']} раз\n"
            found = True
        elif data["mode"] in ["lose_only","sum_only","win_only","win_sum"]:
            found = True
            mode_text = {
                "lose_only":"Проигрыши (кол-во)",
                "sum_only":"Проигрыши (сумма)",
                "win_only":"Выигрыши (кол-во)",
                "win_sum":"Выигрыши (сумма)"
            }[data["mode"]]
            remaining = data["remaining"] if data["remaining"]>0 else data["sum_remaining"]
            text += f"ID: {uid} — {mode_text}: {remaining}\n"
    if not found:
        await message.answer("❌ Сейчас нет активной подкрутки")
        return
    await message.answer(text)

# =========================
# ПРИМЕНЕНИЕ В ИГРЕ
# =========================
def apply_cheat(user_id: int, game: str, result: int, lost_amount: int = 0) -> tuple[int, int]:
    """
    Возвращает новый результат и оставшуюся сумму/кол-во для подкрутки.
    Поддержка проигрышей и выигрышей.
    Аргумент lost_amount используется для sum_only/win_sum.
    """
    # если есть глобальная подкрутка для всех
    global_data = cheat_modes.get("all")
    if global_data and global_data["remaining"] > 0:
        global_data["remaining"] -= 1
        forced = random.choice([1, 2, 3])
        if global_data["remaining"] <= 0:
            cheat_modes.pop("all")
        return forced, 0

    data = cheat_modes.get(user_id)
    if not data or data["mode"] == "normal":
        return result, 0

    # ПРОИГРЫШИ
    if data["mode"] == "lose_only":
        if data["remaining"] > 0:
            data["remaining"] -= 1
            forced = random.choice([1, 2, 3])
            if data["remaining"] <= 0:
                cheat_modes.pop(user_id)
            return forced, 0
    elif data["mode"] == "sum_only":
        if data["sum_remaining"] > 0:
            data["sum_remaining"] -= lost_amount
            forced = random.choice([1, 2, 3])
            if data["sum_remaining"] <= 0:
                cheat_modes.pop(user_id)
            return forced, max(0, data["sum_remaining"])

    # ВЫИГРЫШИ
    elif data["mode"] == "win_only":
        if data["remaining"] > 0:
            data["remaining"] -= 1
            forced = random.choice([8, 9, 10])
            if data["remaining"] <= 0:
                cheat_modes.pop(user_id)
            return forced, 0
    elif data["mode"] == "win_sum":
        if data["sum_remaining"] > 0:
            data["sum_remaining"] -= lost_amount
            forced = random.choice([8, 9, 10])
            if data["sum_remaining"] <= 0:
                cheat_modes.pop(user_id)
            return forced, max(0, data["sum_remaining"])

    return result, 0
