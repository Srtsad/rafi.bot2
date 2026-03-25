# commands/games/slot.py
import asyncio
import random
import time
from aiogram import Router, types, F
from utils.helpers import get_player, save_player, get_mention
from utils import emoji

router = Router()
COOLDOWN = 5  # секунд между спинами

# Игроки для умного слива
smart_lose_list = set()  # добавляй user_id для контроля

@router.message(F.text.lower().startswith("спин"))
async def slot_cmd(message: types.Message):
    text = message.text.lower().strip()
    args = text.split()
    user = message.from_user
    user_id = user.id

    player = await get_player(user_id, user.first_name, user.username)
    mention = await get_mention(user_id, user.first_name)

    # -------------------------
    # Определяем ставку
    # -------------------------
    if len(args) < 2:
        await message.answer(f"{emoji.spin} {mention}, укажите ставку.")
        return

    bet_arg = args[1]
    if bet_arg in ["все", "всё"]:
        bet = player.money
    else:
        try:
            bet = int(bet_arg.replace("$", "").replace(",", ""))
        except ValueError:
            await message.answer(f"{mention}, ставка должна быть числом {emoji.dfd}")
            return

    if bet <= 0:
        await message.answer(f"{mention}, ставка должна быть больше 0 {emoji.dfd}")
        return

    if player.money < bet:
        await message.answer(f"{mention}, у вас недостаточно денег {emoji.dfd}")
        return

    # -------------------------
    # Кулдаун
    # -------------------------
    now = time.time()
    if not player.inventory:
        player.inventory = {}

    last = player.inventory.get("last_slot")
    if last and now - last < COOLDOWN:
        await message.answer(f"{mention}, играть можно раз в {COOLDOWN} секунд {emoji.akes}")
        return

    player.inventory["last_slot"] = now

    # -------------------------
    # Анимация спина 🎰
    # -------------------------
    slot_msg = await message.answer_dice(emoji="🎰")
    await asyncio.sleep(3)
    player.games_played += 1

    # -------------------------
    # Умный слив
    # -------------------------
    cheat_mode = user_id in smart_lose_list
    dice_value = slot_msg.dice.value  # Telegram Dice 1-6

    if cheat_mode:
        if dice_value <= 2:
            win = -int(bet * random.choice([0.3, 0.5, 0.7]))
            text_result = f"Неудачный спин 😵‍💫\n{win}$"
        elif dice_value <= 4:
            win = int(bet * random.choice([0.2, 0.3, 0.5]))
            text_result = f"Почти выигрыш! {emoji.spin}\n+{win}$"
        else:
            win = -int(bet * random.choice([0.5, 0.7, 1]))
            text_result = f"Слив после крутого спина 😵‍💫\n{win}$"
        player.money += win
        await save_player(player)
        await message.answer(f"{mention} | {text_result}")
        return

    # -------------------------
    # Честная игра
    # -------------------------
    roll = random.randint(1, 100)

    if roll <= 40:
        # Полный слив
        player.money -= bet
        text_result = f"{mention}, полный слив {emoji.sds}\n-{bet}$"
    elif roll <= 70:
        # x1.5
        win = int(bet * 1.5)
        player.money += win
        text_result = f"{mention}, удар норм, но не очень {emoji.spin}\n+{win}$"
    elif roll <= 90:
        # x2
        win = bet * 2
        player.money += win
        text_result = f"{mention}, давай почти хороший удар! {emoji.wowo}\n+{win}$"
    elif roll <= 98:
        # x3
        win = bet * 3
        player.money += win
        text_result = f"{mention}, штанга! Минус 50% {emoji.dfy}\n+{win}$"
    else:
        # x5 — Мега джекпот, при условии “777” :)
        win = bet * 5
        player.money += win
        text_result = f"{mention}, 💎 МЕГА ДЖЕКПОТ! 777! {emoji.wowo}\n+{win}$"

    await save_player(player)
    await message.answer(text_result)
