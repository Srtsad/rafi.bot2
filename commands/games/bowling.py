# commands/games/bowling.py
import asyncio
import random
import re
from aiogram import Router, types, F
from utils.helpers import get_player, save_player, get_mention
from utils import emoji
from utils.cheat_control import apply_cheat
import time

router = Router()
COOLDOWN = 5  # секунды между бросками

@router.message(F.text.regexp(r"^боулинг(\s+.*)?", flags=re.IGNORECASE))
async def bowling_cmd(message: types.Message):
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

    # -------------------------
    # Проверка кулдауна
    # -------------------------
    now = time.time()
    last = player.inventory.get("last_bowling") if player.inventory else None
    if last and now - last < COOLDOWN:
        await message.answer(f"{mention}, играть можно каждые {COOLDOWN} сек {emoji.akes}")
        return
    if not player.inventory:
        player.inventory = {}
    player.inventory["last_bowling"] = now

    player.games_played += 1
    potential_lose = bet

    # -------------------------
    # Подкрутка
    # -------------------------
    roll, _ = apply_cheat(player.user_id, "bowling", None, lost_amount=potential_lose)
    if roll is None:
        roll = random.randint(1, 100)

    # -------------------------
    # Определяем результат и анимацию
    # -------------------------
    if roll <= 20:
        win = 0
        text_result = f"{mention} | Мимо! {emoji.sds} (x0)"
        money_change = -min(bet, player.money)
        bowl_animation = "💨🎳"  # промах
    elif roll <= 50:
        win = int(bet * 0.4)
        text_result = f"{mention} | Неудачный бросок {emoji.sd} (x0.4)"
        money_change = -bet + win
        bowl_animation = "⚡🎳"
    elif roll <= 75:
        win = int(bet * 0.7)
        text_result = f"{mention} | Норм {emoji.spin} (x0.7)"
        money_change = -bet + win
        bowl_animation = "👌🎳"
    elif roll <= 90:
        win = int(bet * 1)
        text_result = f"{mention} | Хорошо {emoji.sdsd} (x1)"
        money_change = -bet + win
        bowl_animation = "👍🎳"
    else:  # 91-100
        win = int(bet * 1.5)
        text_result = f"{mention} | СТРАЙК! {emoji.wowo} (x1.5)"
        money_change = -bet + win
        bowl_animation = "💥🎳"

    # -------------------------
    # Обновляем деньги
    # -------------------------
    player.money += money_change
    if player.money < 0:
        player.money = 0
    await save_player(player)

    # -------------------------
    # Показываем результат
    # -------------------------
    await message.answer(f"{bowl_animation} → {text_result}")
