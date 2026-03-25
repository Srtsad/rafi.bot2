# commands/games/basketball.py
import asyncio
import random
import re
import time
from aiogram import Router, types, F
from utils.helpers import get_player, save_player, get_mention
from utils import emoji

router = Router()
COOLDOWN = 5  # секунды между бросками


@router.message(F.text.regexp(r"^баскетбол(\s+.*)?", flags=re.IGNORECASE))
async def basketball_cmd(message: types.Message):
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
            await message.answer(f"{emoji.spin} {mention}, у вас нет денег.")
            return
    elif len(args) >= 2:
        try:
            bet = int(args[1].replace("$", "").replace(",", ""))
        except:
            await message.answer(f"{emoji.akes} {mention}, ставка должна быть числом!")
            return
    else:
        await message.answer(f"{emoji.kqr} {mention}, укажи ставку!")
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
    last = player.inventory.get("last_basketball") if player.inventory else None

    if last and now - last < COOLDOWN:
        await message.answer(f"{mention}, можно играть раз в {COOLDOWN} сек {emoji.akes}")
        return

    if not player.inventory:
        player.inventory = {}

    player.inventory["last_basketball"] = now

    # -------------------------
    # БРОСОК 🏀
    # -------------------------
    basket_msg = await message.answer_dice(emoji="🏀")
    await asyncio.sleep(3)

    result = basket_msg.dice.value  # ← ВАЖНО: ТОЛЬКО ЭТО!

    player.games_played += 1

    # -------------------------
    # ЛОГИКА (ЧЕСТНО ПО АНИМАЦИИ)
    # -------------------------

    # ❌ 1–3 → ПРОМАХ
    if result <= 3:
        lose = bet
        player.money -= lose
        await save_player(player)
        await message.answer(f"{mention} | Промах! {emoji.sds}\n-{lose}$")

    # 🟡 4–5 → КОЛЬЦО (подкрутка)
    elif result <= 5:
        if random.randint(1, 100) <= 70:  # 70% слив
            lose = bet
            player.money -= lose
            await save_player(player)
            await message.answer(f"{mention} | Почти попал {emoji.sd}\n-{lose}$")
        else:
            win = int(bet * 0.5)
            player.money += win
            await save_player(player)
            await message.answer(f"{mention} | Касание кольца {emoji.spin}\n+{win}$")

    # 🟢 6 → ЧИСТОЕ ПОПАДАНИЕ (ВСЕГДА ВЫИГРЫШ)
    else:
        win = bet
        player.money += win
        await save_player(player)
        await message.answer(f"{mention} | Чистое попадание! {emoji.wowo}\n+{win}$")
