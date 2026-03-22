from aiogram import Router, types
from datetime import datetime, timedelta
from utils.helpers import get_player, save_player, get_mention
from utils import emoji

router = Router()
line = "- - - - - - - - - - - - - - - - - - - - - - - - - - - - "
DEPOSIT_PERCENT = 6
BANK_TAX = 5
DEPOSIT_COOLDOWN = timedelta(days=1)


def format_money(value: int):
    return f"{value:,}".replace(",", ".")


def format_time(delta: timedelta):
    seconds = int(delta.total_seconds())
    hours = seconds // 3600
    minutes = (seconds % 3600) // 60
    return f"{hours}ч {minutes}м"


@router.message(lambda m: m.text and m.text.lower() == "банк")
async def cmd_bank(message: types.Message):

    user_id = message.from_user.id
    username = message.from_user.first_name

    player = await get_player(user_id, username)
    mention = await get_mention(user_id, username)

    bank_fmt = format_money(player.bank)
    deposit_fmt = format_money(player.deposit)

    now = datetime.utcnow()

    if player.last_deposit_put:

        next_time = player.last_deposit_put + DEPOSIT_COOLDOWN

        if now >= next_time:
            withdraw_text = f"Можно снять {deposit_fmt}$"
        else:
            left = next_time - now
            withdraw_text = f"Через {format_time(left)}"

    else:
        withdraw_text = "Депозит не использован"

    text = (
        f"<blockquote>"
        f"{emoji.bank} <b>БАНКОВСКИЙ СЧЁТ</b>\n"
        f"{line}\n"
        f"{emoji.wee} <b>Игрок:</b> {mention}\n"
        f"{emoji.stat} <b>Статус:</b> {player.status}\n"
        f"{line}\n"
        f"{emoji.ty7} <b>Баланс банка:</b> {bank_fmt}$\n"
        f"{emoji.ty8} <b>На депозите:</b> {deposit_fmt}$\n"
        f"{line}\n"
        f"{emoji.ty9} <b>Процент депозита:</b> {DEPOSIT_PERCENT}%\n"
        f"{emoji.ty10} <b>Налог на снятие:</b> {BANK_TAX}%\n"
        f"{line}\n"
        f"{emoji.ty11} <b>Снять депозит:</b> {withdraw_text}\n"
        f"</blockquote>"
    )

    await message.answer(text, parse_mode="HTML")


@router.message(lambda m: m.text and m.text.lower().startswith("банк "))
async def cmd_bank_actions(message: types.Message):

    user_id = message.from_user.id
    username = message.from_user.first_name

    player = await get_player(user_id, username)
    mention = await get_mention(user_id, username)

    parts = message.text.lower().split()

    if len(parts) < 3:

        await message.answer(
            f"{mention}, используйте:\n"
            f"{emoji.ty10}банк положить [сумма/всё]\n"
            f"{emoji.ty11}банк снять [сумма/всё]"
        )
        return

    action = parts[1]
    amount_text = parts[2]

    is_all = amount_text in ["все", "всё"]

    if not is_all:
        try:
            amount = int(amount_text)
        except:
            await message.answer(f"{mention}, укажите правильную сумму.{emoji.kpr}")
            return

        if amount <= 0:
            await message.answer(f"{mention}, сумма должна быть больше 0.{emoji.kpr}")
            return

    if action == "положить":

        amount = player.money if is_all else amount

        if player.money < amount:
            await message.answer(f"{mention}, недостаточно денег.{emoji.kae}")
            return

        player.money -= amount
        player.bank += amount

        await save_player(player)

        await message.answer(
            f"{mention}, вы положили {format_money(amount)}$ в банк.{emoji.bank}"
        )

    elif action == "снять":

        if is_all:

            if player.bank <= 0:
                await message.answer(f"{mention}, недостаточно средств.{emoji.bank}")
                return

            amount = int(player.bank * 100 / (100 + BANK_TAX))
            tax = player.bank - amount

        else:

            tax = int(amount * BANK_TAX / 100)
            total = amount + tax

            if player.bank < total:
                await message.answer(
                    f"{mention}, недостаточно средств (с учётом налога).{emoji.bank}"
                )
                return

        player.bank -= (amount + tax)
        player.money += amount

        await save_player(player)

        await message.answer(
            f"{mention}, вы сняли {format_money(amount)}$\n"
            f"{emoji.ty10} Налог: {format_money(tax)}$"
        )

    else:
        await message.answer(
            f"{mention}, используйте: положить / снять{emoji.bank}"
        )


@router.message(lambda m: m.text and m.text.lower() == "депозит")
async def deposit_help(message: types.Message):

    mention = await get_mention(
        message.from_user.id,
        message.from_user.first_name
    )

    await message.answer(
        f"{mention}, команды депозита:\n\n"
        f"{emoji.ty10}депозит положить [сумма]\n"
        f"{emoji.sdsd}депозит снять [сумма/всё]"
    )


@router.message(lambda m: m.text and m.text.lower().startswith("депозит "))
async def cmd_deposit(message: types.Message):

    user_id = message.from_user.id
    username = message.from_user.first_name

    player = await get_player(user_id, username)
    mention = await get_mention(user_id, username)

    parts = message.text.lower().split()

    if len(parts) < 3:

        await message.answer(
            f"{mention}, используйте:\n"
            f"{emoji.ty10}депозит положить [сумма]\n"
            f"{emoji.ka2}депозит снять [сумма]"
        )
        return

    action = parts[1]
    amount_text = parts[2]

    now = datetime.utcnow()

    is_all = amount_text in ["все", "всё"]

    if not is_all:
        try:
            amount = int(amount_text)
        except:
            await message.answer(f"{mention}, укажите правильную сумму.{emoji.bank}")
            return

        if amount <= 0:
            await message.answer(f"{mention}, сумма должна быть больше 0.{emoji.bank}")
            return

    if action == "положить":

        amount = player.bank if is_all else amount

        if player.bank < amount:
            await message.answer(
                f"{mention}, в банке недостаточно денег.{emoji.bank}"
            )
            return

        player.bank -= amount
        player.deposit += amount
        player.last_deposit_put = now

        await save_player(player)

        await message.answer(
            f"{mention}, вы положили {format_money(amount)}$ на депозит.{emoji.ty7}"
        )

    elif action == "снять":

        if not player.last_deposit_put:
            await message.answer(f"{mention}, депозит не использован.{emoji.ty7}")
            return

        next_time = player.last_deposit_put + DEPOSIT_COOLDOWN

        if now < next_time:

            left = next_time - now

            await message.answer(
                f"{emoji.ty7}{mention}, депозит можно снять через {format_time(left)}."
            )
            return

        amount = player.deposit if is_all else amount

        if player.deposit < amount:
            await message.answer(
                f"{mention}, на депозите недостаточно денег.{emoji.kpr}"
            )
            return

        # 🔥 ВОТ ТУТ ПРОЦЕНТЫ
        profit = int(amount * DEPOSIT_PERCENT / 100)
        total = amount + profit

        player.deposit -= amount
        player.bank += total

        await save_player(player)

        await message.answer(
            f"{mention}, вы сняли {format_money(amount)}$ с депозита.{emoji.kpr}\n"
            f"{emoji.ty9} Прибыль: {format_money(profit)}$"
        )

    else:

        await message.answer(
            f"{mention}, используйте: положить / снять{emoji.kpr}"
        )
