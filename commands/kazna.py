from aiogram import Router, types
from database.models import User
from database.db import async_session
from sqlalchemy.future import select

router = Router()


@router.message(lambda m: m.text and m.text.strip().lower() == "казна")
async def cmd_kazna(message: types.Message):
    async with async_session() as session:
        # Берём все записи игроков
        result = await session.execute(select(User))
        players = result.scalars().all()

        total_money = 0
        total_btc = 0.0

        for player in players:
            total_money += (player.money or 0)
            total_money += (player.bank or 0)
            total_money += (player.biz_account or 0)
            total_btc += (player.btc or 0.0)

    # Форматирование
    money_fmt = f"{total_money:,}".replace(",", ".")
    btc_fmt = f"{total_btc:,.8f}".replace(",", ".")

    mention = f'<a href="tg://user?id={message.from_user.id}">{message.from_user.first_name}</a>'

    text = (
        f"🏛 <b>Казна государства</b>\n\n"
        f"👤 Запросил: {mention}\n\n"
        f"💰 <b>Общий капитал:</b> {money_fmt}$\n"
        f"💽 <b>Всего BTC:</b> {btc_fmt}฿\n\n"
        f"📊 Данные собраны со всех счетов игроков"
    )

    await message.answer(text, parse_mode="HTML")