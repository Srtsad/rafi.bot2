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

# Игроки для умного слива
smart_lose_list = set()  # добавляй user_id для контроля


@router.message(F.text.lower().startswith("трейд"))
async def trade_cmd(message: types.Message):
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
    if len(args) < 3:
        await message.answer(f"💹 {mention}, пример: Трейд [вверх/вниз] [ставка]")
        return

    direction = args[1].lower()
    if direction not in ["вверх", "вниз"]:
        await message.answer(f"❌ {mention}, выберите 'вверх' или 'вниз'.")
        return

    # -------------------------
    # СТАВКА
    # -------------------------
    try:
        bet_arg = args[2]
        if bet_arg in ["все", "всё"]:
            bet = player.money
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

    # -------------------------
    # КУЛДАУН
    # -------------------------
    now = time.time()
    last = player.inventory.get("last_trade") if player.inventory else None
    if last and now - last < COOLDOWN:
        await message.answer(f"{mention}, играть можно каждые {COOLDOWN} секунд. Подождите немного 😔")
        return

    if not player.inventory:
        player.inventory = {}
    player.inventory["last_trade"] = now

    player.games_played += 1

    # -------------------------
    # Умный слив / обычная логика
    # -------------------------
    cheat_mode = user_id in smart_lose_list

    # Случайное движение рынка
    market_result = random.choice(["вверх", "вниз"])
    emoji_result = EMOJI_UP if market_result == "вверх" else EMOJI_DOWN
    percent_change = random.randint(1, 99)

    if cheat_mode:
        # Незаметно сливаем или слегка выигрываем
        if direction == market_result and random.random() < 0.5:
            win_amount = int(bet * random.choice([0.1, 0.2, 0.3]))
            text_result = f"Немного повезло {emoji_result}\n+{win_amount}$"
            player.money += win_amount
        else:
            lose_amount = int(bet * random.choice([0.3, 0.5, 0.7, 1]))
            text_result = f"Рынок пошёл не в вашу сторону 😵‍💫 {emoji_result}\n-{lose_amount}$"
            player.money -= lose_amount
        await save_player(player)
        await message.answer(f"{mention} | {text_result}")
        return

    # -------------------------
    # Обычная логика
    # -------------------------
    if direction == market_result:
        win_amount = int(bet * (percent_change / 100))
        player.money += win_amount
        text_result = f"{emoji_result} курс пошёл {market_result} на {percent_change}%\n🤑 Вы выиграли {win_amount}$"
    else:
        lose_amount = int(bet * (percent_change / 100))
        player.money -= lose_amount
        text_result = f"{emoji_result} курс пошёл {market_result} на {percent_change}%\n❌ Вы проиграли {lose_amount}$"

    await save_player(player)
    await message.answer(f"{mention} | {text_result}")
