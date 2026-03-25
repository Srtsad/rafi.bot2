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
    # ЛОГИКА ИТОГОВ
    # -------------------------
    # 🎳 1 → не сбил ни одной → теряем всё
    if result == 1:
        lose = bet
        player.money -= lose
        await save_player(player)
        await message.answer(f"{mention} | Не сбил ни одной кегли {emoji.sds}\n-{lose}$")

    # 🎳 2 → сбил 1 кеглю → теряем 50%
    elif result == 2:
        lose = int(bet * 0.9)
        player.money -= lose
        await save_player(player)
        await message.answer(f"{mention} | Сбил одну кеглю {emoji.sds}\n-{lose}$")

    # 🎳 3 → осталось 3 кегли → остаёмся при своих
    elif result == 3:
        await save_player(player)
        await message.answer(f"{mention} | Осталось 3 кегли, вы остались при своих {emoji.spin}\n0$")

    # 🎳 4 → осталось 2 кегли → даём 30%
    elif result == 4:
        win = int(bet * 0.2)
        player.money += win
        await save_player(player)
        await message.answer(f"{mention} | Осталось 2 кегли, неплохо! {emoji.spin}\n+{win}$")

    # 🎳 5 → осталась 1 кегля → даём 80%
    elif result == 5:
        win = int(bet * 0.5)
        player.money += win
        await save_player(player)
        await message.answer(f"{mention} | Осталась 1 кегля, почти страйк! {emoji.wowo}\n+{win}$")

    # 🎳 6 → СТРАЙК → выигрыш x3
    else:
        win = bet * 1.5
        player.money += win
        await save_player(player)
        await message.answer(f"{mention} | СТРАЙК! {emoji.wowo}\n+{win}$")
