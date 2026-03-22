from aiogram import Router, types
from utils.helpers import get_mention

business_router = Router()

line = "━━━━━━━━━━━━━━━━━━━━"

@business_router.message(lambda m: m.text and m.text.strip().lower() == "список бизнесов")
async def cmd_check_business(message: types.Message):
    user = message.from_user
    mention = await get_mention(user.id, user.first_name or "Игрок")

    text = (
        f"🏙 {mention}, список доступных бизнесов:\n\n"

        f"{line}\n"
        f"💼 <b>ГОРОДСКИЕ БИЗНЕСЫ</b>\n"
        f"{line}\n"
        f"🥪 Ларёк с продуктами — <b>5.000.000$</b>\n"
        f"💨 Вейп-шоп «Пароход» — <b>8.000.000$</b>\n"
        f"🛒 Магазин 24/7 — <b>12.000.000$</b>\n"
        f"🛡 Охранная компания «Затвор» — <b>20.000.000$</b>\n\n"

        f"{line}\n"
        f"💎 <b>ПРЕМИУМ-КОМПЛЕКСЫ</b>\n"
        f"{line}\n"
        f"🚙 Авто-салон — <b>400.000.000$</b>\n"
        f"🎰 Казино «Fortune» — <b>777.777.777$</b>\n\n"

        f"{line}\n"
        f"🏢 <b>КОРПОРАЦИИ И ХОЛДИНГИ</b>\n"
        f"{line}\n"
        f"🏗 Строительная корпорация «Titan» — <b>9.000.000.000$</b>\n\n"

        f"{line}\n"
        f"🛒 <b>КОМАНДЫ ПОКУПКИ</b>\n"
        f"{line}\n"
        f"<code>Купить ларёк</code>\n"
        f"<code>Купить вейпшоп</code>\n"
        f"<code>Купить магазин</code>\n"
        f"<code>Купить охранку</code>\n"
        f"<code>Купить автосалон</code>\n"
        f"<code>Купить казино</code>\n"
        f"<code>Купить корпорацию</code>\n"
        f"{line}"
    )

    await message.answer(text, parse_mode="HTML")
