# commands/games/slot.py
import asyncio
import random
import time
from aiogram import Router, types, F
from utils.helpers import get_player, save_player, get_mention
from utils import emoji
from utils.cheat_control import apply_cheat

router = Router()
COOLDOWN = 5  # секунд

@router.message(F.text.lower().startswith("спин"))
async def slot_cmd(message: types.Message):
    text = message.text.lower().strip()
    args = text.split()
    user = message.from_user
    user_id = user.id

    player = await get_player(user_id, user.first_name, user.username)
    mention = await get_mention(user_id, user.first_name)

    # -------------------------
    # СТАВКА
    # -------------------------
    if len(args) < 2:
        await message.answer(f"{emoji.spin} {mention}, укажите ставку.")
        return

    bet_arg = args[1]

    if bet_arg in ["все", "всё"]:
        bet = player.money
    else:
        try:
            bet = int(bet_arg.replace("$", "").replace(",", ""))
        except ValueError:
            await message.answer(f"{mention}, ставка должна быть числом {emoji.dfd}")
            return

    if bet <= 0:
        await message.answer(f"{mention}, ставка должна быть больше 0 {emoji.dfd}")
        return

    if player.money < bet:
        await message.answer(f"{mention}, у вас недостаточно денег {emoji.dfd}")
        return

    # -------------------------
    # КУЛДАУН
    # -------------------------
    now = time.time()
    if not player.inventory:
        player.inventory = {}

    last = player.inventory.get("last_slot")
    if last and now - last < COOLDOWN:
        await message.answer(f"{mention}, играть можно раз в {COOLDOWN} секунд {emoji.dfd}")
        return

    player.inventory["last_slot"] = now

    # -------------------------
    # СПИСЫВАЕМ ДЕНЬГИ
    # -------------------------
    player.money -= bet
    player.games_played += 1
    await save_player(player)

    # -------------------------
    # АНИМАЦИЯ СЛОТА
    # -------------------------
    slot_msg = await message.answer_dice(emoji="🎰")
    await asyncio.sleep(3)

    # -------------------------
    # ПОДКРУТКА
    # -------------------------
    roll = apply_cheat(player.user_id, slot_msg.dice.value, bet=bet)  # без lost_amount

    # Если подкрутка не активна — делаем случайный бросок
    if roll is None:
        roll = random.randint(1, 100)

    # -------------------------
    # ЛОГИКА ВЫИГРЫША / ПРОИГРЫША
    # -------------------------
    if roll <= 40:  # 40% — проигрыш
        text_result = f"{mention}, вы проиграли {bet}$ {emoji.dfr}"
        money_change = 0  # ставка уже списана
    elif roll <= 70:  # 30% — x1.5
        win = int(bet * 1.5)
        text_result = f"{mention}, вы выиграли {win}$ (x1.5) {emoji.dft}"
        money_change = win
    elif roll <= 90:  # 20% — x2
        win = bet * 2
        text_result = f"{mention}, вы выиграли {win}$ (x2) {emoji.dft}"
        money_change = win
    elif roll <= 98:  # 8% — x3
        win = bet * 3
        text_result = f"{mention}, ДЖЕКПОТ {win}$ (x3) {emoji.dfy}"
        money_change = win
    else:  # 2% — x5
        win = bet * 5
        text_result = f"{mention}, 💎 МЕГА ДЖЕКПОТ {win}$ (x5) {emoji.sds}"
        money_change = win

    # Обновляем деньги
    player.money += money_change
    await save_player(player)

    # Показываем результат
    await message.answer(f"🎰 → {text_result}")
