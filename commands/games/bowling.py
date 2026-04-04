# commands/games/bowling.py
import asyncio
import re
import time
import random
from aiogram import Router, types, F
from utils.helpers import get_player, save_player, get_mention
from utils import emoji

router = Router()
COOLDOWN = 5

# анти-спам во время игры
active_bowling_games = set()

# Можно тут хранить игроков, которых поджидает “умный слив”
smart_lose_list = set()


@router.message(F.text.regexp(r"^боулинг(\s+.*)?", flags=re.IGNORECASE))
async def bowling_cmd(message: types.Message):
    text = message.text.lower().strip()
    user_id = message.from_user.id

    player = await get_player(user_id, message.from_user.first_name, message.from_user.username)
    mention = await get_mention(user_id, message.from_user.first_name)

    # 🔥 БЛОК ЕСЛИ УЖЕ ИГРАЕТ
    if user_id in active_bowling_games:
        await message.answer(f"{mention}, подожди окончания броска 🎳")
        return

    args = text.split()

    # -------------------------
    # СТАВКА
    # -------------------------
    if len(args) >= 2 and args[1] in ["все", "всё"]:
        bet = player.money
        if bet <= 0:
            await message.answer(f"{emoji.spin} {mention}, у вас нет денег.")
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
    last = player.inventory.get("last_bowling") if player.inventory else None

    if last and now - last < COOLDOWN:
        await message.answer(f"{mention}, можно играть раз в {COOLDOWN} сек {emoji.akes}")
        return

    if not player.inventory:
        player.inventory = {}

    # 🔥 НАЧАЛИ ИГРУ — БЛОКИРУЕМ
    active_bowling_games.add(user_id)

    try:
        # -------------------------
        # БРОСОК 🎳
        # -------------------------
        bowl_msg = await message.answer_dice(emoji="🎳")
        await asyncio.sleep(3)

        result = bowl_msg.dice.value
        player.games_played += 1

        # -------------------------
        # ЛОГИКА "ПОДНЯТЬ → СЛИТЬ"
        # -------------------------
        pins_mapping = {1: 0, 2: 1, 3: 7, 4: 8, 5: 9, 6: 10}
        pins = pins_mapping[result]

        cheat_mode = user_id in smart_lose_list

        if cheat_mode:
            if pins >= 4 and pins < 6:
                win = int(bet * random.choice([0.5, 0.7, 0.9]))
                text_result = f"Ого! Отличный бросок! {emoji.wowo}\n+{win}$"
            elif pins >= 6:
                win = -int(bet * random.choice([0.5, 0.7, 1]))
                text_result = f"Промах после страйка 😵‍💫\n{win}$"
            else:
                win = -int(bet * random.choice([0.3, 0.5, 0.7]))
                text_result = f"Не повезло! {emoji.sds}\n{win}$"
            player.money += win

        else:
            if pins == 0:
                lose = bet
                player.money -= lose
                text_result = f"Не сбил ни одной кегли {emoji.sds}\n-{lose}$"
            elif pins == 1:
                lose = int(bet * 0.6)
                player.money -= lose
                text_result = f"Сбил одну кеглю {emoji.sds}\n-{lose}$"
            elif pins == 7:
                lose = int(bet * 0.2)
                player.money -= lose
                text_result = f"Сбил несколько, но слабовато {emoji.spin}\n-{lose}$"
            elif pins == 8:
                win = int(bet * 0.2)
                player.money += win
                text_result = f"Осталось 2 кегли, неплохо {emoji.spin}\n+{win}$"
            elif pins == 9:
                win = int(bet * 0.4)
                player.money += win
                text_result = f"Осталась 1 кегля, почти страйк {emoji.wowo}\n+{win}$"
            else:
                win = int(bet * 1)
                player.money += win
                text_result = f"СТРАЙК! {emoji.wowo}\n+{win}$"

        # 🔥 КУЛДАУН ТЕПЕРЬ ПРАВИЛЬНО — ПОСЛЕ ИГРЫ
        player.inventory["last_bowling"] = time.time()

        await save_player(player)
        await message.answer(f"{mention} | {text_result}")

    finally:
        # 🔥 ВСЕГДА РАЗБЛОКИРУЕМ
        active_bowling_games.discard(user_id)
