import asyncio
from datetime import datetime
from sqlalchemy import select
from aiogram import Router, types
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

from database.models import async_session, User, Business

nalog_router = Router()
PAYMENT_WINDOW = 86400  # 24 часа

# =============================
# Кнопка оплаты
# =============================
def tax_keyboard():
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="💰 Оплатить налоги", callback_data="pay_tax")]
        ]
    )

# =============================
# Функция подсчёта налога
# =============================
def calculate_tax(user, businesses):
    tax = 0

    # Налог на имущество
    if user.property:
        for item in user.property:
            price = item.get("price", 0)
            if price < 1_000_000:
                tax += int(price * 0.05)
            elif price < 100_000_000:
                tax += int(price * 0.03)
            elif price < 1_000_000_000:
                tax += int(price * 0.01)
            else:
                tax += int(price * 0.005)

    # Налог на бизнесы
    if businesses:
        for biz in businesses:
            # Фиксированный налог + 1% от дохода бизнеса
            biz_tax = 50_000 + int(biz.income * 0.01)
            tax += biz_tax

    # 1% с налички при больших деньгах
    if user.money > 1_000_000:
        tax += int(user.money * 0.01)

    return tax

# =============================
# Конфискация имущества
# =============================
def confiscate_property(user):
    if user.property:
        user.property.pop(0)

# =============================
# Оплата налога (callback)
# =============================
@nalog_router.callback_query(lambda c: c.data == "pay_tax")
async def pay_tax(call: types.CallbackQuery):
    async with async_session() as session:
        result = await session.execute(select(User).where(User.user_id == call.from_user.id))
        user = result.scalar_one_or_none()
        if not user:
            await call.answer("❌ Игрок не найден")
            return
        if user.tax_debt <= 0:
            await call.answer("У вас нет налогов")
            return
        if user.money < user.tax_debt:
            await call.answer("Недостаточно денег")
            return
        user.money -= user.tax_debt
        user.tax_debt = 0
        await session.commit()
    await call.message.edit_text("✅ Налоги оплачены")
    await call.answer()

# =============================
# Команда показать налоги
# =============================
@nalog_router.message(lambda m: m.text and m.text.lower() == "налоги")
async def show_taxes(message: types.Message):
    async with async_session() as session:
        result = await session.execute(select(User).where(User.user_id == message.from_user.id))
        user = result.scalar_one_or_none()
        if not user:
            await message.answer("❌ Игрок не найден")
            return

        # Бизнесы
        biz_result = await session.execute(select(Business).where(Business.owner_id == user.user_id))
        businesses = biz_result.scalars().all()

        debt = user.tax_debt
        tax_tomorrow = calculate_tax(user, businesses)

        # Список имущества
        prop_list = []
        if user.property:
            for item in user.property:
                prop_list.append(f"{item.get('emoji', '')} {item.get('name', 'Неизвестно')}")
        prop_text = "\n".join(prop_list) if prop_list else "У вас нет имущества"

        # Список бизнесов
        biz_list = []
        if businesses:
            for biz in businesses:
                biz_list.append(f"🏢 {biz.type} — доход: {biz.income}$")
        biz_text = "\n".join(biz_list) if biz_list else "У вас нет бизнеса"

        text = (
            f"🏛 <b>Налоги</b>\n\n"
            f"📌 Имущество:\n{prop_text}\n\n"
            f"💼 Бизнесы:\n{biz_text}\n\n"
            f"💰 Долг: {debt:,}$\n"
            f"💰 К оплате завтра: {tax_tomorrow:,}$\n"
            f"⏳ Время на оплату: 24 ч"
        )

        await message.answer(text, reply_markup=tax_keyboard(), parse_mode="HTML")

# =============================
# Выдать налог всем игрокам
# =============================
@nalog_router.message(lambda m: m.text and m.text.lower() == "выдатьналог")
async def give_tax_all(message: types.Message, bot=None):
    async with async_session() as session:
        result = await session.execute(select(User))
        users = result.scalars().all()
        for user in users:
            # Бизнесы
            biz_result = await session.execute(select(Business).where(Business.owner_id == user.user_id))
            businesses = biz_result.scalars().all()

            tax = calculate_tax(user, businesses)
            user.tax_debt += tax
            user.last_tax = datetime.utcnow()

            if user.tax_debt > 500_000:
                confiscate_property(user)

            try:
                if bot:
                    await bot.send_message(
                        user.user_id,
                        f"🏛 <b>Налоговая</b>\n\n"
                        f"📄 Начислен налог: {tax:,}$\n"
                        f"💰 Долг: {user.tax_debt:,}$\n"
                        f"⏳ Время на оплату: 24 ч",
                        reply_markup=tax_keyboard(),
                        parse_mode="HTML"
                    )
            except:
                pass
        await session.commit()
    await message.answer("✅ Налоги начислены всем игрокам")