# commands/games/football.py
import asyncio
import random
import time
import re
from aiogram import Router, types, F
from utils.helpers import get_player, save_player, get_mention
from utils import emoji

router = Router()
COOLDOWN = 5  # сек между ударами

# Игроки для умного слива
smart_lose_list = set()  # добавляй user_id для контроля

@router.message(F.text.regexp(r"^футбол(\s+.*)?", flags=re.IGNORECASE))
async def football_cmd(message: types.Message):
    text = message.text.lower().strip()
    user_id = message.from_user.id

    player = await get_player(user_id, message.from_user.first_name, message.from_user.username)
    mention = await get_mention(user_id, message.from_user.first_name)

    args = text.split()

    # -------------------------
    # СТАВКА
    # -------------------------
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
    # КУЛДАУН
    # -------------------------
    now = time.time()
    last = player.inventory.get("last_football") if player.inventory else None
    if last and now - last < COOLDOWN:
        await message.answer(f"{mention}, играть можно раз в {COOLDOWN} сек {emoji.akes}")
        return
    if not player.inventory:
        player.inventory = {}
    player.inventory["last_football"] = now

    # -------------------------
    # Анимация удара ⚽
    # -------------------------
    ball_msg = await message.answer_dice(emoji="⚽")
    await asyncio.sleep(3)
    player.games_played += 1

    # -------------------------
    # Логика умного слива
    # -------------------------
    dice_value = ball_msg.dice.value
    cheat_mode = user_id in smart_lose_list

    # Маппинг броска на результат
    result_mapping = {1: 0, 2: 1, 3: 7, 4: 8, 5: 9, 6: 10}
    pins = result_mapping.get(dice_value, dice_value)

    if cheat_mode:
        if 4 <= pins < 6:
            lose = -int(bet * random.choice([0.3, 0.5]))  # почти хороший удар, штанга минус 30-50%
            text_result = f"Давай почти хороший удар, но штанга 😵‍💫\n{lose}$"
            player.money += lose
        elif pins >= 6:
            lose = -int(bet * random.choice([0.5, 0.7, 1]))  # полный слив
            text_result = f"Мимо ворот! Полный слив 😵‍💫\n{lose}$"
            player.money += lose
        else:
            lose = -int(bet * random.choice([0.2, 0.3]))  # удар норм, но не очень
            text_result = f"Удар норм, но не очень ⚽\n{lose}$"
            player.money += lose
        await save_player(player)
        await message.answer(f"{mention} | {text_result}")
        return

    # -------------------------
    # Обычная логика
    # -------------------------
    if pins == 0:
        lose = bet
        player.money -= lose
        text_result = f"Мимо ворот! Полный слив 😵‍💫\n-{lose}$"
    elif pins == 1:
        lose = int(bet * 0.5)
        player.money -= lose
        text_result = f"Штанга! Минус 50% ⚽\n-{lose}$"
    elif pins == 7:
        lose = int(bet * 0.2)
        player.money -= lose
        text_result = f"Удар норм, но не очень ⚽\n-{lose}$"
    elif pins == 8:
        win = int(bet * 0.2)
        player.money += win
        text_result = f"Давай почти хороший удар! Осталось немного ⚽\n+{win}$"
    elif pins == 9:
        win = int(bet * 0.5)
        player.money += win
        text_result = f"Хороший удар! попал в 9 ⚽\n+{win}$"
    else:  # pins == 10
        win = int(bet * 3)
        player.money += win
        text_result = f"ГОЛ! Отличный удар ⚽\n+{win}$"

    await save_player(player)
    await message.answer(f"{mention} | {text_result}")
