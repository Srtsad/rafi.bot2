from aiogram import Router, types, F
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
import random
from datetime import datetime, timedelta
import asyncio

from utils.helpers import get_player, save_player, get_mention

router = Router()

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
        await message.answer(
            """
🕵 <b>Ограбления</b>

Команды:

🏪 ограбить магазин  
🏛 ограбить мэрию  
🏦 ограбить банк  
🎰 ограбить казино  

👥 Ограбление с другом (ответьте на сообщение):
<code>ограбить банк</code>

⚠ Возможные события:
• успех 💰
• сигнализация 🚨
• тюрьма 🚓
• джекпот 💎

⏳ Кулдаун: 24 часа
""",
            parse_mode="HTML"
        )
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
                f"🚓 {mention}, вы в тюрьме!\n⏳ Осталось {h}ч {m}м",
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
                f"⏳ {mention}, вы уже грабили!\nОсталось {h}ч {m}м",
                parse_mode="HTML"
            )
            return

    # ===== приглашение друга =====
    if message.reply_to_message:
        invited_user = message.reply_to_message.from_user
        invited_id = invited_user.id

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
            f"👥 {mention} предлагает {await get_mention(invited_id)} ограбить {target}",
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
            f"❌ {invited_mention} не подтвердил участие в ограблении."
        )
        del pending_heists[owner_id]


# ==========================
# Обработка ограбления
# ==========================
async def process_heist(message, player, target):
    mention = await get_mention(player.user_id)
    data = HEISTS[target]
    player.last_heist = datetime.utcnow()
    success = random.randint(1, 100) <= data["chance"]

    if not success:
        if random.randint(1, 100) <= 20:
            player.jail_until = datetime.utcnow() + timedelta(hours=JAIL_HOURS)
            await save_player(player)
            await message.answer(
                f"🚓 {mention} поймала полиция!\n⛓ Тюрьма на {JAIL_HOURS} часа",
                parse_mode="HTML"
            )
            return

        await save_player(player)
        await message.answer(
            f"❌ {mention}, сигнализация сработала!",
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
        bonus_text = f"\n💎 Тайный сейф +{bonus:,}$"

    player.money = (player.money or 0) + reward
    await save_player(player)

    await message.answer(
        f"💰 <b>УДАЧНОЕ ОГРАБЛЕНИЕ</b>\n\n"
        f"{mention} ограбил {target}\n"
        f"🤑 Добыча: <b>{reward:,}$</b>{bonus_text}",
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
        await callback.answer("❌ Эта кнопка не для вас", show_alert=True)
        return

    target = data["target"]
    owner = await get_player(owner_id)
    player = await get_player(callback.from_user.id)

    reward = random.randint(HEISTS[target]["min"], HEISTS[target]["max"])
    share = reward // 2
    owner.money += share
    player.money += share

    await save_player(owner)
    await save_player(player)

    owner_mention = await get_mention(owner.user_id)
    player_mention = await get_mention(player.user_id)

    del pending_heists[owner_id]

    await callback.message.edit_text(
        f"💰 {owner_mention} и {player_mention} ограбили {target}\n"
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
        await callback.answer("❌ Эта кнопка не для вас", show_alert=True)
        return

    del pending_heists[owner_id]
    await callback.message.edit_text(
        "❌ Игрок отказался участвовать в ограблении."
    )