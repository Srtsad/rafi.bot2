# commands/games/football.py
import asyncio
import time
import re
from aiogram import Router, types, F
from utils.helpers import get_player, save_player, get_mention
from utils import emoji

router = Router()
COOLDOWN = 5  # секунды между ударами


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
    last = player.inventory.get("last_football") if player.inventory else None
    if last and now - last < COOLDOWN:
        await message.answer(f"{mention}, можно играть раз в {COOLDOWN} сек {emoji.dfd}")
        return

    if not player.inventory:
        player.inventory = {}

    player.inventory["last_football"] = now

    # -------------------------
    # Анимация удара ⚽
    # -------------------------
    ball_msg = await message.answer_dice(emoji="⚽")
    await asyncio.sleep(3)

    result = ball_msg.dice.value  # Telegram Dice: 1–6
    player.games_played += 1

    # -------------------------
    # ЧЕСТНАЯ ЛОГИКА
    # -------------------------
    if result == 1:
        # Полный промах
        player.money -= bet
        await save_player(player)
        await message.answer(f"{mention} | Промах! {emoji.dfd}\n-{bet}$")

    elif result in [2, 3]:
        # Мимо ворот, частичный проигрыш
        lose = int(bet * 0.5)
        player.money -= lose
        await save_player(player)
        await message.answer(f"{mention} | Мимо ворот {emoji.khr}\n-{lose}$")

    elif result == 4:
        # Гол
        win = int(bet * 0.5)
        player.money += win
        await save_player(player)
        await message.answer(f"{mention} | Гол! Отличный удар! {emoji.kp4}+{win}$")

    elif result == 5:
        # Почти супер-гол
        win = int(bet * 0.65)
        player.money += win
        await save_player(player)
        await message.answer(f"{mention} | Почти супер-гол! {emoji.kp4}+{win}$")

    elif result == 6:
        # Супер-гол
        win = bet
        player.money += win
        await save_player(player)
        await message.answer(f"{mention} | Супер-гол! Легендарный удар! {emoji.ka2}+{win}$")
