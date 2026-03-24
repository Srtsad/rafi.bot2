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
        await message.answer(
            f"{mention}, играть можно раз в {COOLDOWN} секунд {emoji.dfd}"
        )
        return

    player.inventory["last_slot"] = now

    # -------------------------
    # СПИСЫВАЕМ ДЕНЬГИ
    # -------------------------
    player.money -= bet
    player.games_played += 1
    await save_player(player)

    # -------------------------
    # АНИМАЦИЯ
    # -------------------------
    await message.answer(f"{emoji.spin} {mention} крутит слот...")
    await message.answer_dice(emoji="🎰")

    await asyncio.sleep(3)

    # -------------------------
    # РАНДОМ + ПОДКРУТКА
    # -------------------------
    roll = random.randint(1, 100)

    # ВАЖНО: используем result!
    result, _ = apply_cheat(player.user_id, "slot", roll, lost_amount=bet)

    # -------------------------
    # ЛОГИКА
    # -------------------------

    # ❌ ПРОИГРЫШ
    if result <= 40:
        await message.answer(
            f"{mention}, вы проиграли {bet}$ {emoji.dfr}"
        )
        return

    # 💰 x1.5
    elif result <= 70:
        win = int(bet * 1.5)
        player.money += win

        await save_player(player)

        await message.answer(
            f"{mention}, вы выиграли {win}$ (x1.5) {emoji.dft}"
        )
        return

    # 💰 x2
    elif result <= 90:
        win = bet * 2
        player.money += win

        await save_player(player)

        await message.answer(
            f"{mention}, вы выиграли {win}$ (x2) {emoji.dft}"
        )
        return

    # 🎰 ДЖЕКПОТ
    elif result <= 98:
        win = bet * 3
        player.money += win

        await save_player(player)

        await message.answer(
            f"{mention}, ДЖЕКПОТ {win}$ (x3) {emoji.dfy}"
        )
        return

    # 💎 МЕГА ДЖЕКПОТ
    else:
        win = bet * 5
        player.money += win

        await save_player(player)

        await message.answer(
            f"{mention}, 💎 МЕГА ДЖЕКПОТ {win}$ (x5) {emoji.sds}"
        )
        return
