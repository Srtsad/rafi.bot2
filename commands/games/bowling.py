# commands/games/bowling.py
import asyncio
import re
import time
from aiogram import Router, types, F
from utils.helpers import get_player, save_player, get_mention
from utils import emoji

router = Router()
COOLDOWN = 5


@router.message(F.text.regexp(r"^боулинг(\s+.*)?", flags=re.IGNORECASE))
async def bowling_cmd(message: types.Message):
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

    player.inventory["last_bowling"] = now

    # -------------------------
    # БРОСОК 🎳
    # -------------------------
    bowl_msg = await message.answer_dice(emoji="🎳")
    await asyncio.sleep(3)

    result = bowl_msg.dice.value
    player.games_played += 1

    # -------------------------
    # ЛОГИКА (СБАЛАНСИРОВАННАЯ)
    # -------------------------

    # 🎳 1 → полный промах
    if result == 1:
        lose = bet
        player.money -= lose
        text_result = f"Не сбил ни одной кегли {emoji.sds}\n-{lose}$"

    # 🎳 2 → очень плохо
    elif result == 2:
        lose = int(bet * 0.6)
        player.money -= lose
        text_result = f"Сбил одну кеглю {emoji.sds}\n-{lose}$"

    # 🎳 3 → почти норм
    elif result == 3:
        lose = int(bet * 0.2)
        player.money -= lose
        text_result = f"Сбил несколько, но слабовато {emoji.spin}\n-{lose}$"

    # 🎳 4 → почти окупился
    elif result == 4:
        win = int(bet * 0.2)
        player.money += win
        text_result = f"Осталось 2 кегли, неплохо {emoji.spin}\n+{win}$"

    # 🎳 5 → хороший бросок (но не жирно)
    elif result == 5:
        win = int(bet * 0.4)
        player.money += win
        text_result = f"Осталась 1 кегля, почти страйк {emoji.wowo}\n+{win}$"

    # 🎳 6 → страйк (урезанный)
    else:
        win = int(bet * 1)
        player.money += win
        text_result = f"СТРАЙК! {emoji.wowo}\n+{win}$"

    await save_player(player)
    await message.answer(f"{mention} | {text_result}")
