# commands/games/basketball.py
import asyncio
import time
import re
from aiogram import Router, types, F
from utils.helpers import get_player, save_player, get_mention
from utils import emoji
from utils.cheat_control import apply_cheat

router = Router()
COOLDOWN = 5  # секунды между бросками


@router.message(F.text.regexp(r"^баскетбол(\s+.*)?", flags=re.IGNORECASE))
async def basketball_cmd(message: types.Message):
    text = message.text.lower().strip()
    user_id = message.from_user.id

    # Получаем игрока
    player = await get_player(
        user_id,
        message.from_user.first_name,
        message.from_user.username
    )
    mention = await get_mention(user_id, message.from_user.first_name)

    args = text.split()

    # Определяем ставку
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

    # Проверяем кулдаун
    now = time.time()
    last = player.inventory.get("last_basketball") if player.inventory else None
    if last and now - last < COOLDOWN:
        await message.answer(
            f"{mention}, играть можно каждые {COOLDOWN} секунд. Подождите немного {emoji.dfd}"
        )
        return

    # Сохраняем таймер последней игры
    if not player.inventory:
        player.inventory = {}
    player.inventory["last_basketball"] = now
    await save_player(player)

    # Бросок
    ball_msg = await message.answer_dice(emoji="🏀")
    await asyncio.sleep(3)
    result = ball_msg.dice.value

    player.games_played += 1
    # Применяем подкрутку (распаковываем кортеж, игнорируем оставшуюся сумму)
    result, _ = apply_cheat(player.user_id, "basketball", result, lost_amount=bet)

    # Списываем/начисляем деньги после броска
    if result <= 1:
        lose = bet
        player.money -= lose
        await save_player(player)
        await message.answer(f"{mention} | К сожалению, промах! {emoji.dfd}\n-{lose}$")

    elif result <= 3:
        lose = int(bet * 0.5)
        player.money -= lose
        await save_player(player)
        await message.answer(f"{mention} | Попытка неудачна {emoji.khr}\n-{lose}$")

    elif result <= 5:
        win = bet * 2
        player.money += win
        await save_player(player)
        await message.answer(f"{mention} | Отличный бросок! {emoji.kp4}+{win}$")

    else:
        win = bet * 3
        player.money += win
        await save_player(player)
        await message.answer(f"{mention} | Супер-бросок! {emoji.ka2} +{win}$")
