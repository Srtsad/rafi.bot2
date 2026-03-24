# utils/cheat_control.py
import random
from aiogram import Router, F
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import StatesGroup, State
from utils.helpers import get_player, get_mention

router = Router()

# структура:
# user_id: {"mode": "lose_only" / "sum_only" / "normal", "remaining": X, "sum_remaining": Y}
cheat_modes = {}

# FSM состояния
class CheatStates(StatesGroup):
    waiting_for_user_id = State()
    waiting_for_choice = State()
    waiting_for_value = State()

# =========================
# /подкрутка
# =========================
@router.message(F.text == "/подкрутка")
async def start_cheat(message, state: FSMContext):
    await message.answer("Введите ID игрока:")
    await state.set_state(CheatStates.waiting_for_user_id)

# =========================
# Ввод ID
# =========================
@router.message(CheatStates.waiting_for_user_id)
async def get_user_id(message, state: FSMContext):
    try:
        target_id = int(message.text)
    except ValueError:
        await message.answer("❌ Некорректный ID!")
        return

    player = await get_player(target_id, "Игрок", "")
    if not player:
        await message.answer("❌ Игрок не найден!")
        return

    await state.update_data(target_id=target_id)
    mention = await get_mention(player.user_id, player.nickname or "Игрок")

    kb = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="Проигрыши (кол-во)", callback_data="choice_count"),
                InlineKeyboardButton(text="Проигрыши (сумма)", callback_data="choice_sum"),
                InlineKeyboardButton(text="Дефолт", callback_data="cheat_normal")
            ]
        ]
    )

    await message.answer(f"Выберите режим для {mention}:", reply_markup=kb)
    await state.set_state(CheatStates.waiting_for_choice)

# =========================
# Выбор режима
# =========================
@router.callback_query(F.data == "choice_count")
async def choose_count(query, state: FSMContext):
    await query.message.answer("Введите количество проигрышей:")
    await state.update_data(choice="count")
    await state.set_state(CheatStates.waiting_for_value)
    await query.answer()

@router.callback_query(F.data == "choice_sum")
async def choose_sum(query, state: FSMContext):
    await query.message.answer("Введите сумму проигрыша:")
    await state.update_data(choice="sum")
    await state.set_state(CheatStates.waiting_for_value)
    await query.answer()

@router.callback_query(F.data == "cheat_normal")
async def cheat_normal(query, state: FSMContext):
    data = await state.get_data()
    user_id = data.get("target_id")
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
        cheat_modes[user_id] = {
            "mode": "lose_only",
            "remaining": value,
            "sum_remaining": 0
        }
        await message.answer(f"✅ Игрок <code>{user_id}</code> проиграет {value} раз.")
    elif choice == "sum":
        cheat_modes[user_id] = {
            "mode": "sum_only",
            "remaining": 0,
            "sum_remaining": value
        }
        await message.answer(f"✅ Игрок <code>{user_id}</code> проиграет {value}$.")

    await state.clear()

# =========================
# СПИСОК
# =========================
@router.message(F.text == "/подкрут список")
async def cheat_list(message):
    text = "📉 Список подкрутки:\n\n"
    found = False
    for uid, data in cheat_modes.items():
        if data["mode"] == "lose_only" and data["remaining"] > 0:
            found = True
            text += f"ID: {uid} — осталось проиграть: {data['remaining']} раз\n"
        elif data["mode"] == "sum_only" and data["sum_remaining"] > 0:
            found = True
            text += f"ID: {uid} — осталось проиграть сумму: {data['sum_remaining']}$\n"
    if not found:
        await message.answer("❌ Сейчас нет активной подкрутки")
        return
    await message.answer(text)

# =========================
# ПРИМЕНЕНИЕ В ИГРЕ
# =========================
def apply_cheat(user_id: int, game: str, result: int, lost_amount: int = 0) -> tuple[int, int]:
    """
    Возвращает новый результат броска и оставшуюся сумму для sum_only.
    Для lose_only результат всегда попадёт в диапазон проигрыша.
    """
    data = cheat_modes.get(user_id)
    if not data or data["mode"] == "normal":
        return result, 0

    # -----------------------
    # ПРОИГРЫШИ ПО КОЛ-ВУ
    # -----------------------
    if data["mode"] == "lose_only":
        if data["remaining"] > 0:
            data["remaining"] -= 1
            # гарантированный проигрыш
            forced = random.choice([1, 2, 3])  # всегда попадет в промах или частичный
            if data["remaining"] == 0:
                cheat_modes[user_id] = {"mode": "normal", "remaining": 0, "sum_remaining": 0}
            return forced, 0

    # -----------------------
    # ПРОИГРЫШИ ПО СУММЕ
    # -----------------------
    if data["mode"] == "sum_only":
        if data["sum_remaining"] > 0:
            # уменьшение суммы
            data["sum_remaining"] -= lost_amount
            # гарантированный проигрыш
            forced = random.choice([1, 2, 3])  # всегда проигрыш
            if data["sum_remaining"] <= 0:
                cheat_modes[user_id] = {"mode": "normal", "remaining": 0, "sum_remaining": 0}
            return forced, max(0, data["sum_remaining"])

    return result, 0
