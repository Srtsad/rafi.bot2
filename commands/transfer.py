from aiogram import Router, types
from decimal import Decimal
from datetime import datetime
from utils.helpers import get_player, save_player, get_mention, update_usernames, async_session
from database.models import User
from sqlalchemy.future import select
from sqlalchemy import or_

router = Router()

DAILY_LIMIT = Decimal("1000000000000")  # 15 млн в день

# ===== Сброс лимита и сохранение в базу =====
async def check_reset(player: User):
    now = datetime.utcnow()
    today_str = now.strftime("%Y-%m-%d")
    if getattr(player, "limit_reset", None) != today_str:
        player.limit_sent = 0
        player.limit_reset = today_str
        await save_player(player)
    return player

# ===== Поиск пользователя по имени =====
async def find_user_by_name(name: str):
    name = name.lstrip("@").strip().lower()
    async with async_session() as session:
        result = await session.execute(
            select(User).where(
                or_(
                    User.nickname.ilike(name),
                    User.username.ilike(name),
                    User.tg_username.ilike(f"%{name}%")
                )
            )
        )
        return result.scalar_one_or_none()

# ===== Команда "Дать" =====
@router.message(lambda m: m.text and m.text.lower().startswith("дать"))
async def cmd_give(message: types.Message):
    sender_user = message.from_user
    sender = await get_player(
        sender_user.id,
        sender_user.first_name,
        f"@{sender_user.username}" if sender_user.username else None
    )

    sender = await check_reset(sender)
    mention_from = await get_mention(sender.user_id)

    parts = message.text.strip().split(maxsplit=2)
    if len(parts) < 2:
        await message.answer(f"❌ {mention_from}, используйте: <b>Дать [@user / ответ] [сумма / всё]</b>", parse_mode="HTML")
        return

    target_user = None
    if message.reply_to_message:
        target_id = message.reply_to_message.from_user.id
        target_user = await get_player(
            target_id,
            message.reply_to_message.from_user.first_name,
            f"@{message.reply_to_message.from_user.username}" if message.reply_to_message.from_user.username else None
        )
    else:
        target_user = await find_user_by_name(parts[1])
        target_id = target_user.user_id if target_user else None

    if not target_user:
        await message.answer(f"❌ {mention_from}, пользователь не найден в базе.", parse_mode="HTML")
        return

    if target_id == sender_user.id:
        await message.answer(f"❌ {mention_from}, вы не можете передавать себе.", parse_mode="HTML")
        return

    mention_to = await get_mention(target_user.user_id)

    # ===== Сумма =====
    if message.reply_to_message:
        amount_text = parts[1] if len(parts) > 1 else ""
    else:
        amount_text = parts[2] if len(parts) > 2 else ""

    if amount_text.lower() in ["всё", "все"]:
        amount = Decimal(sender.money or 0)
    else:
        try:
            amount = Decimal(amount_text)
            if amount <= 0:
                raise ValueError
        except:
            await message.answer(f"❌ {mention_from}, введите корректную сумму.", parse_mode="HTML")
            return

    if amount == 0:
        await message.answer(f"❌ {mention_from}, у вас нет денег.", parse_mode="HTML")
        return

    # ===== Лимит =====
    sent_today = Decimal(str(sender.limit_sent or 0))
    remaining = DAILY_LIMIT - sent_today
    if amount > remaining:
        await message.answer(f"⚠️ {mention_from}, превышен лимит.\n💫 Уже передано: {sent_today:,.2f}$\n🚀 Остаток: {remaining:,.2f}$", parse_mode="HTML")
        return

    # ===== Проверка денег =====
    sender_money = Decimal(sender.money or 0)
    if sender_money < amount:
        await message.answer(f"❌ {mention_from}, недостаточно средств.", parse_mode="HTML")
        return

    # ===== Передача =====
    sender.money = float(sender_money - amount)
    target_user.money = float((target_user.money or 0) + amount)
    sender.limit_sent = float(sent_today + amount)
    await save_player(sender)
    await save_player(target_user)

    await update_usernames(target_id, target_user.username, target_user.tg_username)

    await message.answer(f"✅ {mention_from} передал {amount:,.2f}$ {mention_to}", parse_mode="HTML")

# ===== Команда "Лимит" =====
@router.message(lambda m: m.text and m.text.lower() in ["лимит", "мой лимит"])
async def cmd_my_limit(message: types.Message):
    user = message.from_user
    player = await get_player(user.id, user.first_name, f"@{user.username}" if user.username else None)
    player = await check_reset(player)
    sent_today = Decimal(str(player.limit_sent or 0))
    remaining = DAILY_LIMIT - sent_today
    mention = await get_mention(player.user_id)

    await message.answer(f"💰 {mention}, ваш лимит:\n💫 Уже передано: {sent_today:,.2f}$\n🚀 Осталось: {remaining:,.2f}$", parse_mode="HTML")
