from aiogram import Router, types
from utils.helpers import get_player, save_player, ENERGY_MAX, ENERGY_INTERVAL, ENERGY_TICK
import time

router = Router()

@router.message(lambda m: m.text and m.text.lower() == "энергия")
async def cmd_energy(message: types.Message):
    user = message.from_user

    player = await get_player(
        user.id,
        user.first_name,
        f"@{user.username}" if user.username else None
    )

    now = time.time()

    # если нет времени последнего тика
    if not player.last_energy_tick:
        player.last_energy_tick = now
        await save_player(player)

    last_tick = player.last_energy_tick

    # сколько прошло времени
    elapsed = now - last_tick
    ticks = int(elapsed // ENERGY_INTERVAL)

    if ticks > 0:
        # добавляем энергию
        player.energy = min(ENERGY_MAX, player.energy + ticks * ENERGY_TICK)

        # обновляем тик
        player.last_energy_tick = last_tick + ticks * ENERGY_INTERVAL

        await save_player(player)

    # время до следующего восстановления
    remaining = ENERGY_INTERVAL - ((now - player.last_energy_tick) % ENERGY_INTERVAL)
    minutes, seconds = divmod(int(remaining), 60)

    if player.energy >= ENERGY_MAX:
        text = f"⚡ ЭНЕРГИЯ ПОЛНАЯ\n\n{player.energy} / {ENERGY_MAX}"
    else:
        text = (
            f"⚡ ТВОЯ ЭНЕРГИЯ\n\n"
            f"{player.energy} / {ENERGY_MAX}\n"
            f"+{ENERGY_TICK} каждые {ENERGY_INTERVAL//60} минут\n\n"
            f"⏳ До следующего восстановления: {minutes:02d}:{seconds:02d}"
        )

    await message.answer(text)