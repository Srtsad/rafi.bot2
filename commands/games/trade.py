# commands/games/trade.py

import asyncio
import time
import random
from aiogram import Router, types, F
from utils.helpers import get_player, save_player, get_mention

router = Router()
COOLDOWN = 5  # секунд между играми
EMOJI_UP = "📈"
EMOJI_DOWN = "📉"


@router.message(F.text.lower().startswith("трейд"))
async def trade_cmd(message: types.Message):
    text = message.text.lower().strip()
    user_id = message.from_user.id

    # ✅ Асинхронное получение игрока
    player = await get_player(
        user_id,
        message.from_user.first_name,
        message.from_user.username
    )
    mention = await get_mention(user_id, message.from_user.first_name)

    args = text.split()

    if len(args) < 3:
        await message.answer(f"💹 {mention}, пример: Трейд [вверх/вниз] [ставка]")
        return

    direction = args[1].lower()
    if direction not in ["вверх", "вниз"]:
        await message.answer(f"❌ {mention}, выберите 'вверх' или 'вниз'.")
        return

    try:
        bet_arg = args[2]
        if bet_arg in ["все", "всё"]:
            bet = player.money
            if bet <= 0:
                await message.answer(f"❌ {mention}, у вас нет денег для ставки.")
                return
        else:
            bet = int(bet_arg.replace("$", "").replace(",", ""))
    except ValueError:
        await message.answer(f"💰 {mention}, ставка должна быть числом или 'все/всё'")
        return

    if bet <= 0:
        await message.answer(f"🚫 {mention}, ставка слишком мала.")
        return

    if player.money < bet:
        await message.answer(f"❌ {mention}, недостаточно средств.")
        return

    # ✅ Кулдаун
    now = time.time()
    last = player.inventory.get("last_trade") if player.inventory else None
    if last and now - last < COOLDOWN:
        await message.answer(f"{mention}, играть можно каждые {COOLDOWN} секунд. Подождите немного 😔")
        return

    # Сохраняем таймер
    if not player.inventory:
        player.inventory = {}
    player.inventory["last_trade"] = now
    await save_player(player)

    # Случайное движение рынка
    result = random.choice(["вверх", "вниз"])
    emoji_result = EMOJI_UP if result == "вверх" else EMOJI_DOWN
    percent_change = random.randint(1, 99)

    if direction == result:
        win_amount = int(bet * (percent_change / 100))
        player.money += win_amount
        await save_player(player)
        await message.answer(
            f"{mention}, {emoji_result} курс пошёл {result} на {percent_change}%\n"
            f"🤑 Ваш выигрыш составил {win_amount}$"
        )
    else:
        lose_amount = int(bet * (percent_change / 100))
        player.money -= lose_amount
        await save_player(player)
        await message.answer(
            f"{mention}, {emoji_result} курс пошёл {result} на {percent_change}%\n"
            f"❌ Ваш проигрыш составил {lose_amount}$"
        )

    player.games_played += 1
    await save_player(player)