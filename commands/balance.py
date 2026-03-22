from aiogram import Router, types
from utils.helpers import get_player, get_mention  # версии async
from utils import emoji
router = Router()

line = "- - - - - - - - - - - - - - - - - - - - - - - - - - - - - - "
@router.message(lambda m: m.text and m.text.lower() in ["б", "баланс"])
async def cmd_balance(message: types.Message):
    user_id = message.from_user.id
    username = message.from_user.first_name

    # Асинхронно получаем игрока
    player = await get_player(user_id, username)
    if not player:
        return await message.answer("❌ Игрок не найден в базе.")

    # Асинхронно формируем упоминание
    mention = await get_mention(player.user_id, player.username)

    money = f"{player.money:,}".replace(",", ".")
    biz_account = f"{player.biz_account:,}".replace(",", ".")
    bank = f"{player.bank:,}".replace(",", ".")
    btc = round(player.btc or 0.0, 8)

    text = (
        f"{line}\n"
        f"<blockquote>\n"
        f"{emoji.wee} <b>Игрок:</b> {mention}\n"
        f"{emoji.mani} <b>Деньги:</b> {money}$\n"
        f"{emoji.cart} <b>Бизнес счёт:</b> {biz_account}$\n"
        f"{emoji.bank} <b>Банк:</b> {bank}$\n"
        f"{emoji.btc} <b>Биткоины:</b> {btc}฿\n"
        f"</blockquote>"
        f"{line}\n"
    )

    await message.answer(text, parse_mode="HTML")
