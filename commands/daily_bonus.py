from aiogram import Router, types
import random
from datetime import datetime, timedelta
from utils.helpers import get_player, save_player

router = Router()

BONUS_COOLDOWN = 24  # часы


# ===== Команда "Бонус / Ежедневный бонус" =====
@router.message(lambda message: message.text and message.text.lower().strip() in ["бонус", "ежедневный бонус"])
async def daily_bonus_command(message: types.Message):
    user = message.from_user
    player = await get_player(user.id, user.first_name, f"@{user.username}" if user.username else None)

    now = datetime.utcnow()

    if player.last_bonus_time:
        next_bonus = player.last_bonus_time + timedelta(hours=BONUS_COOLDOWN)
        if now < next_bonus:
            remaining = next_bonus - now
            hours = remaining.seconds // 3600
            minutes = (remaining.seconds % 3600) // 60
            await message.answer(
                f"⏳ Бонус можно получать раз в 24 часа.\n"
                f"Вернитесь через {hours}ч {minutes}мин!"
            )
            return

    # ===== Выдаём бонус =====
    if random.choice([True, False]):
        money = random.randint(500_000, 5_000_000)
        player.money = (player.money or 0) + money
        text = (
            f"🎉 Поздравляем! Вы получили 💸 {money:,} монет!\n"
            f"Приходите завтра за новым бонусом!"
        )
    else:
        exp = random.randint(50, 300)
        player.exp = (player.exp or 0) + exp
        text = (
            f"✨ Отлично! Вы получили 💪🏽 {exp} Силы!\n"
            f"Возвращайтесь через 24 часа за новым бонусом!"
        )

    player.last_bonus_time = now
    await save_player(player)

    await message.answer(text)
