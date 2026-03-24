from aiogram import Router, types, F
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
import random
from datetime import datetime, timedelta
import asyncio
from utils import emoji
from html import escape
from utils.helpers import get_player, save_player, get_mention

router = Router()
line = "- - - - - - - - - - - - - - - - - - - - - - - - - - - - "
HEIST_COOLDOWN = 24
JAIL_HOURS = 2

HEISTS = {
    "магазин": {"min": 50000, "max": 500000, "chance": 70},
    "мэрию": {"min": 1000000, "max": 10000000, "chance": 45},
    "банк": {"min": 5000000, "max": 50000000, "chance": 35},
    "казино": {"min": 10000000, "max": 100000000, "chance": 25},
}

pending_heists = {}


# ==========================
# Основной роутер сообщений
# ==========================
@router.message(lambda message: message.text and message.text.lower().startswith(("ограбить", "ограбление")))
async def heist_router(message: types.Message):

    text = message.text.lower()

    if text == "ограбление":
        text_msg = (

            f"{escape('💰')} <b>Ограбления</b>\n"
            f"{line}\n\n"
            f"<b>Команды ограблений:</b>\n"
            f"🏪 <b>ограбить магазин</b>\n"
            f"🏛 <b>ограбить мэрию</b>\n"
            f"🏦 <b>ограбить банк</b>\n"
            f"🎰 <b>ограбить казино</b>\n\n"
            f"👥 <b>С другом:</b>\n"
            f"<code>ограбить банк</code>\n\n"
            f"{line}\n\n"
            f"<b>Возможные события:</b>\n"
            f"• успех 💰\n"
            f"• сигнализация 🚨\n"
            f"• тюрьма 🚓\n"
            f"• джекпот 💎\n\n"
            f"{line}\n"
            f"⏳ <b>Кулдаун:</b> 24 часа"
        )
        await message.answer(text_msg, parse_mode="HTML")
        return

    parts = text.split()
    if len(parts) < 2:
        return

    target = parts[1]

    if target not in HEISTS:
        await message.answer("❌ Такого места для ограбления нет.")
        return

    user = message.from_user

    player = await get_player(
        user.id,
        user.first_name,
        f"@{user.username}" if user.username else None
    )

    mention = await get_mention(player.user_id)
    now = datetime.utcnow()

    # ===== тюрьма =====
    if getattr(player, "jail_until", None):
        if now < player.jail_until:
            remain = player.jail_until - now
            h = remain.seconds // 3600
            m = (remain.seconds % 3600) // 60
            await message.answer(
                f"{emoji.ty24} {mention}, вы в тюрьме!\n{emoji.ty23} Осталось {h}ч {m}м",
                parse_mode="HTML"
            )
            return

    # ===== кулдаун =====
    if player.last_heist:
        next_heist = player.last_heist + timedelta(hours=HEIST_COOLDOWN)
        if now < next_heist:
            remain = next_heist - now
            h = remain.seconds // 3600
            m = (remain.seconds % 3600) // 60
            await message.answer(
                f"{emoji.ty23} {mention}, вы уже грабили!\nОсталось {h}ч {m}м",
                parse_mode="HTML"
            )
            return

    # ===== приглашение друга =====
    if message.reply_to_message:
        invited_user = message.reply_to_message.from_user
        invited_id = invited_user.id

        invited_player = await get_player(invited_id)

        # Проверка кулдауна у друга
        if invited_player.last_heist:
            next_heist = invited_player.last_heist + timedelta(hours=HEIST_COOLDOWN)
            if now < next_heist:
                await message.answer("🥶 У напарника ещё кулдаун на ограбление")
                return

        keyboard = InlineKeyboardMarkup(
            inline_keyboard=[
                [
                    InlineKeyboardButton(
                        text="✅ Принять",
                        callback_data=f"heist_accept:{user.id}"
                    ),
                    InlineKeyboardButton(
                        text="❌ Отказаться",
                        callback_data=f"heist_decline:{user.id}"
                    )
                ]
            ]
        )

        pending_heists[user.id] = {
            "target": target,
            "invited": invited_id,
            "message": message,
            "time": datetime.utcnow()
        }

        await message.answer(
            f"{emoji.ty25} {mention} предлагает {await get_mention(invited_id)} ограбить {target}",
            reply_markup=keyboard,
            parse_mode="HTML"
        )

        asyncio.create_task(heist_timeout(user.id))
        return

    # обычное ограбление без друга
    await process_heist(message, player, target)


# ==========================
# Таймер приглашения
# ==========================
async def heist_timeout(owner_id):
    await asyncio.sleep(60)
    if owner_id in pending_heists:
        data = pending_heists[owner_id]
        msg = data["message"]
        invited = data["invited"]
        invited_mention = await get_mention(invited)
        await msg.reply(
            f"{emoji.ty26} {invited_mention} не подтвердил участие в ограблении."
        )
        del pending_heists[owner_id]


# ==========================
# Обработка ограбления
# ==========================
async def process_heist(message, player, target):
    mention = await get_mention(player.user_id)
    data = HEISTS[target]

    now = datetime.utcnow()
    player.last_heist = now

    success = random.randint(1, 100) <= data["chance"]

    if not success:
        if random.randint(1, 100) <= 20:
            player.jail_until = now + timedelta(hours=JAIL_HOURS)
            await save_player(player)
            await message.answer(
                f"{emoji.ty24} {mention} поймала полиция!\n⛓ Тюрьма на {JAIL_HOURS} часа",
                parse_mode="HTML"
            )
            return

        await save_player(player)
        await message.answer(
            f"{emoji.ty24} {mention}, сигнализация сработала!",
            parse_mode="HTML"
        )
        return

    reward = random.randint(data["min"], data["max"])

    if random.randint(1, 100) <= 5:
        reward *= 3

    bonus_text = ""
    if random.randint(1, 100) <= 10:
        bonus = random.randint(1000000, 5000000)
        reward += bonus
        bonus_text = f"\n{emoji.ty27} Тайный сейф +{bonus:,}$"

    player.money = (player.money or 0) + reward
    await save_player(player)

    await message.answer(
        f"{emoji.ty24} <b>УДАЧНОЕ ОГРАБЛЕНИЕ</b>\n\n"
        f"{mention} ограбил {target}\n"
        f"{emoji.sdsd} Добыча: <b>{reward:,}$</b>{bonus_text}",
        parse_mode="HTML"
    )


# ==========================
# Принять
# ==========================
@router.callback_query(lambda c: c.data.startswith("heist_accept"))
async def accept_heist(callback: types.CallbackQuery):
    owner_id = int(callback.data.split(":")[1])
    if owner_id not in pending_heists:
        return

    data = pending_heists[owner_id]

    if callback.from_user.id != data["invited"]:
        await callback.answer("🥶 Эта кнопка не для вас", show_alert=True)
        return

    target = data["target"]
    owner = await get_player(owner_id)
    player = await get_player(callback.from_user.id)

    now = datetime.utcnow()

    # Проверка кулдауна у обоих
    for p in [owner, player]:
        if p.last_heist:
            next_heist = p.last_heist + timedelta(hours=HEIST_COOLDOWN)
            if now < next_heist:
                await callback.answer("😒 У кого-то из вас ещё кулдаун", show_alert=True)
                return

    reward = random.randint(HEISTS[target]["min"], HEISTS[target]["max"])
    share = reward // 2

    owner.money += share
    player.money += share

    # КУЛДАУН ОБОИМ
    owner.last_heist = now
    player.last_heist = now

    await save_player(owner)
    await save_player(player)

    owner_mention = await get_mention(owner.user_id)
    player_mention = await get_mention(player.user_id)

    del pending_heists[owner_id]

    await callback.message.edit_text(
        f"{emoji.ty28} {owner_mention} и {player_mention} ограбили {target}\n"
        f"Каждый получил {share:,}$",
        parse_mode="HTML"
    )


# ==========================
# Отказ
# ==========================
@router.callback_query(lambda c: c.data.startswith("heist_decline"))
async def decline_heist(callback: types.CallbackQuery):
    owner_id = int(callback.data.split(":")[1])
    if owner_id not in pending_heists:
        return

    data = pending_heists[owner_id]

    if callback.from_user.id != data["invited"]:
        await callback.answer("🥶 Эта кнопка не для вас", show_alert=True)
        return
