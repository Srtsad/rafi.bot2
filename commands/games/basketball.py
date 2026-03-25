# commands/games/basketball.py
import asyncio
import time
import re
from aiogram import Router, types, F
from utils.helpers import get_player, save_player, get_mention
from utils import emoji

router = Router()
COOLDOWN = 5  # секунд между бросками


@router.message(F.text.regexp(r"^баскетбол(\s+.*)?", flags=re.IGNORECASE))
async def basketball_cmd(message: types.Message):
    text = message.text.lower().strip()
    user_id = message.from_user.id

    # Получаем игрока
    player = await get_player(user_id, message.from_user.first_name, message.from_user.username)
    mention = await get_mention(user_id, message.from_user.first_name)

    args = text.split()

    # -------------------------
    # Определяем ставку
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
    # Кулдаун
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
    # Бросок 🏀
    # -------------------------
    basket_msg = await message.answer_dice(emoji="🏀")
    await asyncio.sleep(3)

    result = basket_msg.dice.value
    player.games_played += 1

    # -------------------------
    # Логика выигрыша / проигрыша
    # -------------------------

    if result == 1:  # мяч крутился и промах → теряем всё
        lose = bet
        player.money -= lose
        await save_player(player)
        await message.answer(f"{mention} | Мяч отскочил мимо корзины! {emoji.sds}\n-{lose}$")

    elif result == 2:  # мяч отскочил мимо корзины → теряем половину
        lose = int(bet * 0.6)
        player.money -= lose
        await save_player(player)
        await message.answer(f"{mention} | Мяч крутился вокруг кольца и промах! {emoji.sd}\n-{lose}$")

    elif result == 3:  # мяч застрял → теряем 80%
        lose = int(bet * 0.8)
        player.money -= lose
        await save_player(player)
        await message.answer(f"{mention} | Мяч застрял в корзине! {emoji.spin}\n-{lose}$")

    elif result == 4:  # крутится, попал → +40%
        win = int(bet * 0.4)
        player.money += win
        await save_player(player)
        await message.answer(f"{mention} | Мяч крутится вокруг кольца и попал! {emoji.spin}\n+{win}$")

    else:  # 5–6 чистое попадание → +1.5х
        win = bet * 1.5
        player.money += win
        await save_player(player)
        await message.answer(f"{mention} | Чистое попадание! {emoji.wowo}\n+{win}$")
