import asyncio
import time
import re
import random
from aiogram import Router, types, F
from utils.helpers import get_player, save_player, get_mention
from utils import emoji
from utils.cheat_control import apply_cheat

router = Router()
COOLDOWN = 5


@router.message(F.text.regexp(r"^боулинг(\s+.*)?", flags=re.IGNORECASE))
async def bowling_cmd(message: types.Message):
    text = message.text.lower().strip()
    user_id = message.from_user.id

    player = await get_player(
        user_id,
        message.from_user.first_name,
        message.from_user.username
    )
    mention = await get_mention(user_id, message.from_user.first_name)

    args = text.split()

    if len(args) >= 2 and args[1] in ["все", "всё"]:
        bet = player.money
        if bet <= 0:
            await message.answer(f"{emoji.sd} {mention}, у вас нет денег.")
            return
    elif len(args) >= 2:
        try:
            bet = int(args[1].replace("$", "").replace(",", ""))
        except:
            await message.answer(f"{emoji.sd} {mention}, ставка должна быть числом!")
            return
    else:
        await message.answer(f"🎳 {mention}, укажите ставку!")
        return

    if bet <= 0:
        await message.answer(f"{emoji.wee} {mention}, ставка слишком мала.")
        return

    if player.money < bet:
        await message.answer(f"{emoji.sds} {mention}, недостаточно средств.")
        return

    now = time.time()
    last = player.inventory.get("last_bowling") if player.inventory else None

    if last and now - last < COOLDOWN:
        await message.answer(
            f"{mention}, играть можно каждые {COOLDOWN} сек {emoji.akes}"
        )
        return

    if not player.inventory:
        player.inventory = {}
    player.inventory["last_bowling"] = now

    bowl_msg = await message.answer_dice(emoji="🎳")
    await asyncio.sleep(3)

    player.games_played += 1
    player.money -= bet

    roll = random.randint(1, 100)

    # Применяем подкрутку (распаковываем кортеж, игнорируем оставшуюся сумму)
    result, _ = apply_cheat(player.user_id, "bowling", roll, lost_amount=bet)

    if roll <= 20:  # 20%
        win = 0
        text_result = f"{mention} | Мимо! {emoji.sds} (x0)"
    elif roll <= 50:  # 30%
        win = int(bet * 0.4)
        text_result = f"{mention} | Неудачный бросок {emoji.sd} (x0.4)"
    elif roll <= 75:  # 25%
        win = int(bet * 0.7)
        text_result = f"{mention} | Норм {emoji.spin} (x0.7)"
    elif roll <= 90:  # 15%
        win = int(bet * 1)
        text_result = f"{mention} | Хорошо {emoji.sdsd} (x1)"
    else:  # 10%
        win = int(bet * 1.5)
        text_result = f"{mention} | СТРАЙК! {emoji.wowo} (x1.5)"

    player.money += win
    if player.money < 0:
        player.money = 0

    await save_player(player)
    await message.answer(text_result)
