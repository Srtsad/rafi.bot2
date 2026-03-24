# commands/games/dice.py
import asyncio
import time
from aiogram import Router, types, F
from utils.helpers import get_player, save_player, get_mention
from utils import emoji
from utils.cheat_control import apply_cheat

router = Router()
COOLDOWN = 3  # секунды между играми


@router.message(F.text.lower().startswith("кубик"))
async def dice_cmd(message: types.Message):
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

    # Проверка числа
    if len(args) < 2:
        await message.answer(f"{mention} | укажите число от 1 до 6 {emoji.kqr}")
        return

    try:
        number = int(args[1])
    except ValueError:
        await message.answer(f"{mention} | число должно быть от 1 до 6 {emoji.kae}")
        return

    if number < 1 or number > 6:
        await message.answer(f"{mention} | можно выбрать число только от 1 до 6 {emoji.akes}")
        return

    # Проверка ставки
    if len(args) < 3:
        await message.answer(f"{mention} | укажите ставку {emoji.kpr}")
        return

    bet_arg = args[2]
    if bet_arg in ["все", "всё"]:
        bet = player.money
        if bet <= 0:
            await message.answer(f"{emoji.akes} {mention}, у вас нет денег для ставки.")
            return
    else:
        try:
            bet = int(bet_arg.replace("$", "").replace(",", ""))
        except ValueError:
            await message.answer(f"{mention} | ставка должна быть числом или 'все/всё'{emoji.dfd}")
            return

    if bet <= 0:
        await message.answer(f"{mention} | ставка слишком мала {emoji.dfd}")
        return

    if player.money < bet:
        await message.answer(f"{mention} | недостаточно средств {emoji.sds}")
        return

    # Кулдаун
    now = time.time()
    last = player.inventory.get("last_dice") if player.inventory else None
    if last and now - last < COOLDOWN:
        await message.answer(f"{mention} | подождите пару секунд {emoji.akes}")
        return

    # Сохраняем таймер
    if not player.inventory:
        player.inventory = {}
    player.inventory["last_dice"] = now
    await save_player(player)

    # 🎲 бросок кубика
    dice_msg = await message.answer_dice(emoji="🎲")
    await asyncio.sleep(3)
    result = dice_msg.dice.value

    player.games_played += 1

    # Применяем подкрутку (распаковываем кортеж, игнорируем оставшуюся сумму)
    result, _ = apply_cheat(player.user_id, "dice", result, lost_amount=bet)

    # Обработка результата
    if result != number:
        player.money -= bet
        await save_player(player)
        await message.answer(
            f"{mention} | К сожалению вы не угадали число! {emoji.kp7}\n"
            f"Выпало: {result}\n"
            f"-{bet}$"
        )
        return

    # Выигрыш
    win = bet * 2
    player.money += win
    await save_player(player)
    await message.answer(
        f"{mention} | ВЫ УГАДАЛИ ЧИСЛО {result}! {emoji.kp7}\n"
        f"+{win}$"
    )
