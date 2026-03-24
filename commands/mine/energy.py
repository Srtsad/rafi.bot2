from aiogram import Router, types
from utils.helpers import get_player, save_player, ENERGY_MAX, ENERGY_INTERVAL, ENERGY_TICK
import time
from utils import emoji
from html import escape

router = Router()

line = "- - - - - - - - - - - - - - - - - - - - - - - - - - - -"

@router.message(lambda m: m.text and m.text.lower() == "энергия")
async def cmd_energy(message: types.Message):
    user = message.from_user

    # получаем игрока
    player = await get_player(
        user.id,
        user.first_name,
        f"@{user.username}" if user.username else None
    )

    now = time.time()

    if not player.last_energy_tick:
        player.last_energy_tick = now
        await save_player(player)

    last_tick = player.last_energy_tick
    elapsed = now - last_tick
    ticks = int(elapsed // ENERGY_INTERVAL)

    if ticks > 0:
        player.energy = min(ENERGY_MAX, player.energy + ticks * ENERGY_TICK)
        player.last_energy_tick = last_tick + ticks * ENERGY_INTERVAL
        await save_player(player)

    remaining = ENERGY_INTERVAL - ((now - player.last_energy_tick) % ENERGY_INTERVAL)
    minutes, seconds = divmod(int(remaining), 60)

    display_name = player.nickname or "Игрок"
    mention = f'<a href="tg://user?id={user.id}">{escape(display_name)}</a>'

    # оформление цитаты
    if player.energy >= ENERGY_MAX:
        text = (
            f"<blockquote>"
            f"{emoji.eng} <b>ЭНЕРГИЯ ПОЛНАЯ</b>\n"
            f"{line}\n"
            f"{emoji.ty20} Игрок: {mention}\n"
            f"{emoji.ty21} Энергия: {player.energy} / {ENERGY_MAX}\n"
            f"{line}"
            f"</blockquote>"
        )
    else:
        text = (
            f"<blockquote>"
            f"{emoji.eng} <b>ТВОЯ ЭНЕРГИЯ</b>\n"
            f"{line}\n"
            f"{emoji.ty20} Игрок: {mention}\n"
            f"{emoji.ty21} Энергия: {player.energy} / {ENERGY_MAX}\n"
            f"{emoji.ty22} +{ENERGY_TICK} каждые {ENERGY_INTERVAL // 60} минут\n"
            f"{emoji.ty23} До следующего восстановления: {minutes:02d}:{seconds:02d}\n"
            f"{line}"
            f"</blockquote>"
        )

    await message.answer(text, parse_mode="HTML")