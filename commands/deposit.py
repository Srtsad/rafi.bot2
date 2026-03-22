from aiogram import Router, types
from datetime import datetime, timedelta
from database.models import SessionLocal, User

router = Router()

PERCENT = 0.06  # 6% прибыли

def can_do(last_time):
    if not last_time:
        return True
    return datetime.utcnow() - last_time >= timedelta(days=1)

def get_player_sync(user_id: int, username: str):
    """Получаем игрока из БД или создаём нового"""
    db = SessionLocal()
    try:
        player = db.query(User).filter(User.user_id == user_id).first()
        if not player:
            player = User(
                user_id=user_id,
                username=username,
                tg_username=username,
                registration_date=datetime.utcnow(),
                last_active=datetime.utcnow()
            )
            db.add(player)
            db.commit()
            db.refresh(player)
        return player
    finally:
        db.close()

def save_player_sync(player):
    """Сохраняем изменения игрока"""
    db = SessionLocal()
    try:
        db.merge(player)
        db.commit()
    finally:
        db.close()

@router.message(lambda m: m.text and m.text.lower().startswith("депозит"))
async def deposit_cmd(message: types.Message):
    args = message.text.lower().split()
    player = get_player_sync(message.from_user.id, message.from_user.first_name)

    if len(args) < 3:
        return await message.answer("❌ Используй: Депозит положить/снять сумма/всё")

    action = args[1]
    value = args[2]

    if action == "положить":
        last_time = player.last_deposit_put
        if last_time and not can_do(last_time):
            return await message.answer("⏳ Депозит можно пополнять раз в сутки")

        amount = player.bank if value == "всё" else int(value)
        if player.bank < amount or amount <= 0:
            return await message.answer("❌ Недостаточно денег в банке")

        player.bank -= amount
        player.deposit += amount
        player.last_deposit_put = datetime.utcnow()
        save_player_sync(player)
        return await message.answer(f"💵 Ты положил в депозит {amount}$")

    elif action == "снять":
        last_time = player.last_deposit_take
        if last_time and not can_do(last_time):
            return await message.answer("⏳ Депозит можно снимать раз в сутки")

        amount = player.deposit if value == "всё" else int(value)
        if player.deposit < amount or amount <= 0:
            return await message.answer("❌ Недостаточно средств в депозите")

        profit = int(amount * PERCENT)
        total = amount + profit

        player.deposit -= amount
        player.bank += total
        player.last_deposit_take = datetime.utcnow()
        save_player_sync(player)

        return await message.answer(
            f"💎 Ты снял депозит\n"
            f"💵 Сумма: {amount}$\n"
            f"〽 Проценты: +{profit}$"
        )

    else:
        return await message.answer("❌ Действие: положить или снять")