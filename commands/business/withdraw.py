# commands/business/withdraw.py
import time
from aiogram import Router, types
from sqlalchemy import select
from database.models import async_session, User
from utils.helpers import get_mention

router = Router()

# ===== Команда "Вывести [сумма / всё]" =====
@router.message(lambda m: m.text and m.text.lower().startswith("вывести"))
async def cmd_withdraw(message: types.Message):
    user_id = message.from_user.id
    mention = await get_mention(user_id, message.from_user.first_name or "Игрок")

    parts = message.text.strip().split(maxsplit=1)
    if len(parts) < 2:
        await message.answer(
            f"❌ {mention}, используйте: <b>Вывести [сумма / всё]</b>",
            parse_mode="HTML"
        )
        return

    amount_text = parts[1].lower()

    async with async_session() as session:
        async with session.begin():
            # Получаем пользователя
            result = await session.execute(select(User).where(User.user_id == user_id))
            player = result.scalar_one_or_none()

            if not player:
                await message.answer(f"❌ {mention}, пользователь не найден в базе.")
                return

            biz_total = player.biz_account or 0
            if biz_total <= 0:
                await message.answer(f"❌ {mention}, у вас нет денег на бизнес-счёте.")
                return

            # Определяем сумму
            if amount_text in ["всё", "все"]:
                amount = biz_total
            else:
                try:
                    amount = float(amount_text.replace(".", "").replace(",", ""))
                    if amount <= 0:
                        raise ValueError
                except ValueError:
                    await message.answer(f"❌ {mention}, введите корректную сумму для вывода.", parse_mode="HTML")
                    return
                if amount > biz_total:
                    await message.answer(
                        f"❌ {mention}, у вас нет столько на бизнес-счёте.\n💳 Баланс: {biz_total:,.0f}$",
                        parse_mode="HTML"
                    )
                    return

            # Переводим деньги с бизнес-счёта на основной
            player.biz_account -= amount
            player.money += amount

            # Сохраняем изменения
            session.add(player)

    await message.answer(
        f"✅ {mention}, вы успешно вывели {amount:,.0f}$ с бизнес-счёта!\n"
        f"💰 Деньги на руках: {player.money:,.0f}$\n"
        f"💳 Баланс бизнес-счёта: {player.biz_account:,.0f}$",
        parse_mode="HTML"
    )
