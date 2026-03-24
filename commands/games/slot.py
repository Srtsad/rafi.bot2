# commands/games/slot.py
import asyncio
import random
import time
from aiogram import Router, types, F
from utils.helpers import get_player, save_player, get_mention
from utils import emoji
from utils.cheat_control import apply_cheat

router = Router()

COOLDOWN = 5  # секунд между играми


@router.message(F.text.lower().startswith("спин"))
async def slot_cmd(message: types.Message):

    text = message.text.lower().strip()
    args = text.split()
    user = message.from_user
    user_id = user.id

    player = await get_player(user_id, user.first_name, user.username)
    mention = await get_mention(user_id, user.first_name)

    # -------------------------
    # ПРОВЕРКА СТАВКИ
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
        await message.answer(
            f"{mention}, играть можно раз в {COOLDOWN} секунд {emoji.dfd}"
        )
        return

    player.inventory["last_slot"] = now

    # -------------------------
    # СПИСЫВАЕМ СТАВКУ
    # -------------------------
    player.money -= bet
    await save_player(player)

    # -------------------------
    # АНИМАЦИЯ СЛОТА
    # -------------------------
    await message.answer(f"{emoji.spin} {mention} крутит слот...")

    slot_msg = await message.answer_dice(emoji="🎰")

    await asyncio.sleep(3)

    # -------------------------
    # РАНДОМ
    # -------------------------
    roll = random.randint(1, 100)

    player.games_played += 1

    # Применяем подкрутку (распаковываем кортеж, игнорируем оставшуюся сумму)
    result, _ = apply_cheat(player.user_id, "slot", roll, lost_amount=bet)
    # -------------------------
    # ЛОГИКА ИГРЫ
    # -------------------------

    # полный проигрыш
    if roll <= 40:

        await save_player(player)

        await message.answer(
            f"{mention}, вы проиграли {bet}$ {emoji.dfr}"
        )
        return

    # маленький выигрыш
    elif roll <= 70:

        win = int(bet * 1.5)
        player.money += win

        await save_player(player)

        await message.answer(
            f"{mention}, вы выиграли {win}$ (x1.5) {emoji.dft}"
        )
        return

    # x2
    elif roll <= 90:

        win = bet * 2
        player.money += win

        await save_player(player)

        await message.answer(
            f"{mention}, вы выиграли {win}$ (x2) {emoji.dft}"
        )
        return

    # джекпот
    elif roll <= 98:

        win = bet * 3
        player.money += win

        await save_player(player)

        await message.answer(
            f"{mention}, ДЖЕКПОТ {win}$ (x3) {emoji.dfy}"
        )
        return

    # мегаджекпот
    else:

        win = bet * 5
        player.money += win

        await save_player(player)

        await message.answer(
            f"{mention}, 💎 МЕГА ДЖЕКПОТ {win}$ (x5) {emoji.sds}"
        )
        return
