# commands/games/casino.py
import random
import time
import re
from aiogram import Router, types, F
from utils.helpers import get_player, save_player, get_mention
from utils import emoji
from utils.cheat_control import apply_cheat

router = Router()
COOLDOWN = 5  # секунды между играми


@router.message(F.text.regexp(r"^казино(\s+.*)?", flags=re.IGNORECASE))
async def casino_cmd(message: types.Message):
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

    # Проверка ставки
    if len(args) == 1:
        await message.answer(f"{emoji.sd} {mention}, вы не ввели ставку.")
        return

    if args[1] in ["все", "всё"]:
        bet = player.money
        if bet <= 0:
            await message.answer(f"{emoji.khr} {mention}, у вас нет денег для ставки.")
            return
    else:
        try:
            bet = int(args[1].replace("$", "").replace(",", ""))
        except:
            await message.answer(f"{emoji.kpr} {mention}, укажите сумму ставки.")
            return

    if bet <= 0:
        await message.answer(f"{emoji.spin} {mention}, ставка слишком мала.")
        return

    if player.money < bet:
        await message.answer(f"{emoji.kpr} {mention}, недостаточно средств.")
        return

    # Кулдаун
    now = time.time()
    last = player.inventory.get("last_casino") if player.inventory else None
    if last and now - last < COOLDOWN:
        await message.answer(
            f"{mention}, играть можно каждые {COOLDOWN} секунд. Подождите немного {emoji.kae}"
        )
        return

    # Сохраняем таймер
    if not player.inventory:
        player.inventory = {}
    player.inventory["last_casino"] = now
    await save_player(player)

    # 🎰 СЛУЧАЙНЫЙ РЕЗУЛЬТАТ
    roll = random.randint(1, 100)
    player.games_played += 1

    # 💸 сначала списываем ставку
    player.money -= bet

    # Применяем подкрутку (распаковываем кортеж, игнорируем оставшуюся сумму)
    result, _ = apply_cheat(player.user_id, "casino", roll, lost_amount=bet)

    # 🎲 логика казино (игрок в среднем проигрывает)
    if roll <= 15:  # 15% — полный слив
        win = 0
        text = f"{mention}, вы всё проиграли (x0) {emoji.dfd}"

    elif roll <= 50:  # 35% — сильный проигрыш
        win = int(bet * 0.5)
        text = f"{mention}, вы проиграли {bet - win}$ (x0.5) {emoji.dfr}"

    elif roll <= 80:  # 30% — ничего не выиграл
        win = bet
        text = f"{mention}, вы остались при своих (x1) {emoji.spin}"

    elif roll <= 95:  # 15% — небольшой выигрыш
        win = int(bet * 1.5)
        text = f"{mention}, небольшой выигрыш {win}$ (x1.5) {emoji.khr}"

    else:  # 5% — джекпот
        win = bet * 3
        text = f"{mention}, ДЖЕКПОТ {win}$ (x3) {emoji.wowo}"

    # 💰 начисляем выигрыш
    player.money += win

    # 🛡 защита от минуса
    if player.money < 0:
        player.money = 0

    # 💾 сохраняем 1 раз
    await save_player(player)

    # 📩 отправка
    await message.answer(text)
