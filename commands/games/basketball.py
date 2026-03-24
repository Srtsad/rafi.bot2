# commands/games/basketball.py
import asyncio
from aiogram import Router, types, F
from utils.helpers import get_player, save_player, get_mention
from utils import emoji
from utils.cheat_control import apply_cheat
import re
router = Router()
COOLDOWN = 5  # секунды между бросками


@router.message(F.text.regexp(r"^баскетбол(\s+.*)?", flags=re.IGNORECASE))
async def basketball_cmd(message: types.Message):
    text = message.text.lower().strip()
    user_id = message.from_user.id

    # Получаем игрока
    player = await get_player(
        user_id,
        message.from_user.first_name,
        message.from_user.username
    )
    mention = await get_mention(user_id, message.from_user.first_name)

    args = text.split()

    # Определяем ставку
    if len(args) >= 2 and args[1] in ["все", "всё"]:
        bet = player.money
        if bet <= 0:
            await message.answer(f"{emoji.spin} {mention}, у вас нет денег для ставки.")
            return
    elif len(args) >= 2:
        try:
            bet = int(args[1].replace("$", "").replace(",", ""))
        except:
            await message.answer(f"{emoji.akes} {mention}, ставка должна быть числом!")
            return
    else:
        await message.answer(f"{emoji.kqr} {mention}, укажите ставку!")
        return

    if bet <= 0:
        await message.answer(f"{emoji.kqr} {mention}, ставка слишком мала.")
        return

    if player.money < bet:
        await message.answer(f"{emoji.kqr} {mention}, недостаточно средств.")
        return

    # -------------------------
    # Бросок с анимацией эмодзи
    # -------------------------

    ball_msg = await message.answer_dice(emoji="🏀")
    await asyncio.sleep(3)

    player.games_played += 1
    potential_lose = bet

    # применяем подкрутку
    result, remaining_sum = apply_cheat(player.user_id, "basketball", None, lost_amount=potential_lose)

    # если подкрутка не активна → берем реальный бросок
    if result is None:
        result = ball_msg.dice.value

    # -------------------------
    # ЛОГИКА ПРОИГРЫША / ВЫИГРЫША
    # -------------------------
    if result == 1:  # полный проигрыш
        lose = min(potential_lose, remaining_sum if remaining_sum else potential_lose)
        player.money -= lose
        await save_player(player)
        await message.answer(f"{mention} | Промах! {emoji.dfd}\n-{lose}$")

    elif result <= 3:  # частичный проигрыш
        lose = min(int(bet * 0.5), remaining_sum if remaining_sum else int(bet * 0.5))
        player.money -= lose
        await save_player(player)
        await message.answer(f"{mention} | Неудача {emoji.khr}\n-{lose}$")

    elif result <= 5:  # обычный выигрыш
        win = bet * 2
        player.money += win
        await save_player(player)
        await message.answer(f"{mention} | Отличный бросок! {emoji.kp4}+{win}$")

    else:  # супер выигрыш
        win = bet * 3
        player.money += win
        await save_player(player)
        await message.answer(f"{mention} | Супер бросок! {emoji.ka2}+{win}$")
