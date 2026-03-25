# commands/games/darts.py
import asyncio
import random
import re
import time
from aiogram import Router, types, F
from utils.helpers import get_player, save_player, get_mention
from utils import emoji
from utils.cheat_control import apply_cheat

router = Router()
COOLDOWN = 5  # секунды между бросками

@router.message(F.text.regexp(r"^дартс(\s+.*)?", flags=re.IGNORECASE))
async def darts_cmd(message: types.Message):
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
            await message.answer(f"{mention}, ставка должна быть числом! {emoji.dfd}")
            return
    else:
        await message.answer(f"{mention}, укажите ставку! {emoji.dfd}")
        return

    if bet <= 0:
        await message.answer(f"{mention}, ставка слишком мала. {emoji.sd}")
        return
    if player.money < bet:
        await message.answer(f"{mention}, недостаточно средств. {emoji.sd}")
        return

    # -------------------------
    # Проверка кулдауна
    # -------------------------
    now = time.time()
    last = player.inventory.get("last_darts") if player.inventory else None
    if last and now - last < COOLDOWN:
        await message.answer(f"{mention}, играть можно каждые {COOLDOWN} сек {emoji.dfd}")
        return
    if not player.inventory:
        player.inventory = {}
    player.inventory["last_darts"] = now

    # -------------------------
    # Анимация броска 🎯
    # -------------------------
    dart_msg = await message.answer_dice(emoji="🎯")
    await asyncio.sleep(3)

    player.games_played += 1

    # -------------------------
    # Подкрутка (умный слив)
    # -------------------------
    roll = apply_cheat(player.user_id, dart_msg.dice.value, bet=bet)  # теперь корректно

    # Если подкрутка не активна — используем значение с dice Telegram
    if roll is None:
        roll = dart_msg.dice.value  # Telegram Dice: 1–6

    # -------------------------
    # Логика выигрыша / проигрыша
    # -------------------------
    if roll == 1:  # полный промах
        lose = int(bet * 0.65)
        player.money -= lose
        await save_player(player)
        await message.answer(f"{mention} | Полный промах! {emoji.sds}\n-{lose}$")

    elif roll == 2:  # частичный промах
        lose = bet
        player.money -= lose
        await save_player(player)
        await message.answer(f"{mention} | Неудачный бросок {emoji.sd}\n-{lose}$")

    elif roll <= 4:  # средний бросок → остаёмся при своих
        await save_player(player)
        await message.answer(f"{mention} | Средний бросок, вы остались при своих {emoji.spin}\n0$")

    elif roll == 5:  # хороший бросок (+50%)
        win = int(bet * 0.5)
        player.money += win
        await save_player(player)
        await message.answer(f"{mention} | Хороший бросок! {emoji.dfr}+{win}$")

    else:  # roll == 6 → отличный бросок (+65%)
        win = int(bet * 1)
        player.money += win
        await save_player(player)
        await message.answer(f"{mention} | Отличный бросок в яблочко! {emoji.wowo}+{win}$")
