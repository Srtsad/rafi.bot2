# commands/games/darts.py
import asyncio
import random
import re
import time
from aiogram import Router, types, F
from utils.helpers import get_player, save_player, get_mention

router = Router()
COOLDOWN = 5  # секунды между бросками

# Игроки для умного слива
smart_lose_list = set()  # добавляй user_id для контроля

@router.message(F.text.regexp(r"^дартс(\s+.*)?", flags=re.IGNORECASE))
async def darts_cmd(message: types.Message):
    text = message.text.lower().strip()
    user_id = message.from_user.id

    # Получаем игрока
    player = await get_player(user_id, message.from_user.first_name, message.from_user.username)
    mention = await get_mention(user_id, message.from_user.first_name)

    args = text.split()

    # -------------------------
    # СТАВКА
    # -------------------------
    if len(args) >= 2 and args[1] in ["все", "всё"]:
        bet = player.money
        if bet <= 0:
            await message.answer(f"🎯 {mention}, у вас нет денег для ставки.")
            return
    elif len(args) >= 2:
        try:
            bet = int(args[1].replace("$", "").replace(",", ""))
        except ValueError:
            await message.answer(f"{mention}, ставка должна быть числом! 🎯")
            return
    else:
        await message.answer(f"{mention}, укажите ставку! 🎯")
        return

    if bet <= 0:
        await message.answer(f"{mention}, ставка слишком мала. 🎯")
        return
    if player.money < bet:
        await message.answer(f"{mention}, недостаточно средств. 🎯")
        return

    # -------------------------
    # КУЛДАУН
    # -------------------------
    now = time.time()
    last = player.inventory.get("last_darts") if player.inventory else None
    if last and now - last < COOLDOWN:
        await message.answer(f"{mention}, играть можно раз в {COOLDOWN} сек 🎯")
        return

    if not player.inventory:
        player.inventory = {}
    player.inventory["last_darts"] = now

    player.games_played += 1

    # -------------------------
    # Анимация броска 🎯
    # -------------------------
    dart_msg = await message.answer_dice(emoji="🎯")
    await asyncio.sleep(3)

    # -------------------------
    # Умный слив / обычная логика
    # -------------------------
    cheat_mode = user_id in smart_lose_list
    dice_value = dart_msg.dice.value  # Telegram Dice: 1–6

    if cheat_mode:
        # Незаметно сливаем или слегка выигрываем
        if dice_value >= 5:
            lose = -int(bet * random.choice([0.5, 0.7, 1]))
            text_result = f"Промах после отличного броска 😵‍💫\n{lose}$"
            player.money += lose
        elif dice_value >= 3:
            win = int(bet * random.choice([0.3, 0.5, 0.7]))
            text_result = f"Почти попал! 🎯\n+{win}$"
            player.money += win
        else:
            lose = -int(bet * random.choice([0.3, 0.5, 0.7]))
            text_result = f"Не повезло! 🎯\n{lose}$"
            player.money += lose
        await save_player(player)
        await message.answer(f"{mention} | {text_result}")
        return

    # -------------------------
    # Обычная логика
    # -------------------------
    if dice_value == 1:  # полный промах
        lose = bet
        player.money -= lose
        text_result = f"Полный промах! 🎯\n-{lose}$"
    elif dice_value == 2:  # частичный промах
        lose = int(bet * 0.6)
        player.money -= lose
        text_result = f"Неудачный бросок 🎯\n-{lose}$"
    elif dice_value <= 4:  # средний бросок → остаёмся при своих
        text_result = f"Средний бросок, вы остались при своих 🎯\n0$"
    elif dice_value == 5:  # хороший бросок (+50%)
        win = int(bet * 0.5)
        player.money += win
        text_result = f"Хороший бросок! 🎯 +{win}$"
    else:  # dice_value == 6 → отличный бросок (+100%)
        win = int(bet * 1)
        player.money += win
        text_result = f"Отличный бросок в яблочко! 🎯 +{win}$"

    await save_player(player)
    await message.answer(f"{mention} | {text_result}")
