# commands/games/football.py
import asyncio
import time
import re
from aiogram import Router, types, F
from utils.helpers import get_player, save_player, get_mention
from utils import emoji
from utils.cheat_control import apply_cheat

router = Router()
COOLDOWN = 5  # секунды между ударами

@router.message(F.text.regexp(r"^футбол(\s+.*)?", flags=re.IGNORECASE))
async def football_cmd(message: types.Message):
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
    last = player.inventory.get("last_football") if player.inventory else None
    if last and now - last < COOLDOWN:
        await message.answer(f"{mention}, играть можно каждые {COOLDOWN} секунд {emoji.dfd}")
        return
    if not player.inventory:
        player.inventory = {}
    player.inventory["last_football"] = now

    # -------------------------
    # Анимация удара ⚽
    # -------------------------
    ball_msg = await message.answer_dice(emoji="⚽")
    await asyncio.sleep(3)

    player.games_played += 1
    potential_lose = bet

    # -------------------------
    # Подкрутка
    # -------------------------
    result, remaining_sum = apply_cheat(player.user_id, "football", None, lost_amount=potential_lose)

    # Если подкрутка не активна — используем значение dice
    if result is None:
        result = ball_msg.dice.value  # Telegram Dice: 1–6

    # -------------------------
    # Логика исхода
    # -------------------------
    if result == 1:
        # Полный промах
        lose = min(potential_lose, remaining_sum if remaining_sum else potential_lose)
        player.money -= lose
        await save_player(player)
        await message.answer(f"{mention} | Промах! {emoji.dfd}\n-{lose}$")
    elif result in [2, 3]:
        # Мимо ворот, частичный проигрыш
        lose = min(int(bet * 0.5), remaining_sum if remaining_sum else int(bet * 0.5))
        player.money -= lose
        await save_player(player)
        await message.answer(f"{mention} | Мимо ворот {emoji.khr}\n-{lose}$")
    elif result == 4:
        # Гол, умеренный выигрыш
        win = int(bet * 1.5)
        player.money += win
        await save_player(player)
        await message.answer(f"{mention} | Гол! Отличный удар! {emoji.kp4}+{win}$")
    elif result >= 5:
        # Супер-гол, редкий крупный выигрыш
        win = bet * 2
        player.money += win
        await save_player(player)
        await message.answer(f"{mention} | Супер-гол! Легендарный удар! {emoji.ka2}+{win}$")
