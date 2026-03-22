import random
import asyncio
import time
from datetime import datetime
from aiogram import Router, types, F
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, CallbackQuery
from sqlalchemy import select
from database.models import User, Duel, async_session

duel_router = Router()

# -----------------------
# Игроки
# -----------------------

async def get_mention(user_id):
    async with async_session() as session:
        result = await session.execute(select(User).where(User.user_id == user_id))
        user = result.scalar_one_or_none()
        if user:
            name = user.nickname or user.username or "Игрок"
            return f'<a href="tg://user?id={user_id}">{name}</a>'
        return "Игрок"

async def user_in_duel(user_id):
    async with async_session() as session:
        result = await session.execute(
            select(Duel).where(
                (Duel.p1 == user_id) | (Duel.p2 == user_id),
                Duel.status.in_(["wait", "fight"])
            )
        )
        return result.scalar_one_or_none() is not None

# -----------------------
# Клавиатура боя
# -----------------------

def fight_kb(duel_id):
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="⚔️ Атака", callback_data=f"d_atk_{duel_id}")],
            [InlineKeyboardButton(text="🎯 Прицел", callback_data=f"d_aim_{duel_id}")],
            [InlineKeyboardButton(text="❤️ Лечение", callback_data=f"d_heal_{duel_id}")],
            [InlineKeyboardButton(text="🛡 Уклон", callback_data=f"d_dodge_{duel_id}")],
            [InlineKeyboardButton(text="🪨 Камень", callback_data=f"d_stone_{duel_id}")],
            [InlineKeyboardButton(text="🏳️ Сдаться", callback_data=f"d_surrender_{duel_id}")]
        ]
    )

# -----------------------
# Текст боя
# -----------------------

async def fight_text(d: Duel, last=""):
    return (
        f"⚔️ <b>ДУЭЛЬ</b>\n\n"
        f"{await get_mention(d.p1)} — {d.hp1} HP\n"
        f"{await get_mention(d.p2)} — {d.hp2} HP\n\n"
        f"{last}\n\n"
        f"👉 Ход: {await get_mention(d.turn)}"
    )

# -----------------------
# Обновление сообщения
# -----------------------

async def update_fight(bot, duel: Duel, last=""):
    await bot.edit_message_text(
        chat_id=duel.chat_id,
        message_id=duel.message_id,
        text=await fight_text(duel, last),
        reply_markup=fight_kb(duel.id),
        parse_mode="HTML"
    )

# -----------------------
# Таймер хода
# -----------------------

async def turn_timer(duel_id: int, bot):
    await asyncio.sleep(120)
    async with async_session() as session:
        duel = await session.get(Duel, duel_id)
        if not duel or duel.status != "fight":
            return
        if time.time() - duel.last_turn_time < 120:
            return
        await bot.send_message(
            duel.chat_id,
            f"⏰ {await get_mention(duel.turn)} не сделал ход, ход пропущен",
            parse_mode="HTML"
        )
        duel.turn = duel.p2 if duel.turn == duel.p1 else duel.p1
        duel.last_turn_time = time.time()
        session.add(duel)
        await session.commit()
        asyncio.create_task(turn_timer(duel.id, bot))

# -----------------------
# Таймер на принятие
# -----------------------

async def accept_timer(duel_id: int, bot):
    await asyncio.sleep(60)
    async with async_session() as session:
        duel = await session.get(Duel, duel_id)
        if not duel or duel.status != "wait":
            return
        duel.status = "end"
        duel.p2 = None
        session.add(duel)
        await session.commit()
        await bot.send_message(
            duel.chat_id,
            f"❌ Дуэль {await get_mention(duel.p1)} не была принята",
            parse_mode="HTML"
        )

# -----------------------
# Создание дуэли
# -----------------------

@duel_router.message(F.text.casefold().startswith("дуэль"))
async def duel_start(message: types.Message):
    user = message.from_user
    opponent = message.reply_to_message.from_user if message.reply_to_message else None
    if await user_in_duel(user.id):
        return await message.answer("❌ Ты уже в дуэли")
    if opponent:
        if opponent.id == user.id:
            return await message.answer("❌ Нельзя вызвать себя")
        if await user_in_duel(opponent.id):
            return await message.answer("❌ Игрок уже в дуэли")
    async with async_session() as session:
        duel = Duel(
            p1=user.id,
            p2=opponent.id if opponent else None,
            hp1=100,
            hp2=100,
            turn=None,
            status="wait",
            chat_id=message.chat.id,
            message_id=0,
            last_turn_time=time.time()
        )
        session.add(duel)
        await session.commit()
        kb = InlineKeyboardMarkup(
            inline_keyboard=[
                [InlineKeyboardButton(text="⚔️ Принять", callback_data=f"d_ac_{duel.id}")],
                [InlineKeyboardButton(text="❌ Отмена", callback_data=f"d_dc_{duel.id}")]
            ]
        )
        txt = f"⚔️ {await get_mention(user.id)} вызывает на дуэль"
        msg = await message.answer(txt, reply_markup=kb, parse_mode="HTML")
        duel.message_id = msg.message_id
        session.add(duel)
        await session.commit()
        asyncio.create_task(accept_timer(duel.id, message.bot))

# -----------------------
# Команды текстом
# -----------------------

@duel_router.message(F.text.casefold() == "сдаться")
async def command_surrender(message: types.Message):
    async with async_session() as session:
        result = await session.execute(
            select(Duel).where(
                (Duel.p1 == message.from_user.id) | (Duel.p2 == message.from_user.id),
                Duel.status == "fight"
            )
        )
        duel = result.scalar_one_or_none()
        if not duel:
            return await message.answer("❌ Нет активной дуэли для сдачи")
        winner = duel.p2 if message.from_user.id == duel.p1 else duel.p1
        duel.status = "end"
        duel.p1 = winner
        duel.p2 = message.from_user.id
        duel.hp1 = 100
        duel.hp2 = 0
        session.add(duel)
        await session.commit()
        await message.answer(
            f"🏳️ {await get_mention(message.from_user.id)} сдался\n"
            f"🏆 Победитель: {await get_mention(winner)}",
            parse_mode="HTML"
        )

@duel_router.message(F.text.casefold() == "отменить дуэль")
async def command_cancel(message: types.Message):
    async with async_session() as session:
        result = await session.execute(
            select(Duel).where(
                Duel.p1 == message.from_user.id,
                Duel.status == "wait"
            )
        )
        duel = result.scalar_one_or_none()
        if not duel:
            return await message.answer("❌ Нет дуэли для отмены")
        duel.status = "end"
        duel.p2 = None
        session.add(duel)
        await session.commit()
        await message.answer("❌ Дуэль отменена")

# -----------------------
# Callback
# -----------------------

@duel_router.callback_query(F.data.startswith("d_"))
async def duel_cb(call: CallbackQuery):
    data = call.data.split("_")
    act = data[1]
    duel_id = int(data[2])
    async with async_session() as session:
        duel = await session.get(Duel, duel_id)
        if not duel:
            return await call.answer("❌ Дуэль не найдена")
        user = call.from_user
        enemy = duel.p2 if user.id == duel.p1 else duel.p1
        me_hp = "hp1" if user.id == duel.p1 else "hp2"
        en_hp = "hp2" if user.id == duel.p1 else "hp1"
        # Принять
        if act == "ac":
            if user.id == duel.p1:
                return await call.answer("❌ Нельзя принять свою дуэль")
            if duel.p2 and user.id != duel.p2:
                return await call.answer("❌ Не твоя дуэль")
            duel.p2 = user.id
            duel.status = "fight"
            duel.turn = random.choice([duel.p1, duel.p2])
            duel.last_turn_time = time.time()
            session.add(duel)
            await session.commit()
            await update_fight(call.bot, duel, "🔥 Бой начался")
            asyncio.create_task(turn_timer(duel.id, call.bot))
            return await call.answer()
        # Отмена
        if act == "dc":
            if user.id != duel.p1:
                return await call.answer()
            duel.status = "end"
            duel.p2 = None
            session.add(duel)
            await session.commit()
            await call.message.edit_text("❌ Дуэль отменена")
            return await call.answer()
        # Сдаться
        if act == "surrender":
            if user.id not in [duel.p1, duel.p2]:
                return await call.answer("❌ Ты не участвуешь в дуэли")
            winner = duel.p2 if user.id == duel.p1 else duel.p1
            duel.status = "end"
            duel.p1 = winner
            duel.p2 = user.id
            duel.hp1 = 100
            duel.hp2 = 0
            session.add(duel)
            await session.commit()
            await call.message.edit_text(
                f"🏳️ {await get_mention(user.id)} сдался\n"
                f"🏆 Победитель: {await get_mention(winner)}",
                parse_mode="HTML"
            )
            return await call.answer()
        # Ход
        if duel.status != "fight":
            return await call.answer("❌ Дуэль еще не началась")
        if user.id != duel.turn:
            return await call.answer("❌ Не твой ход")
        text = ""
        if act == "atk":
            dmg = random.randint(10, 25)
            setattr(duel, en_hp, max(0, getattr(duel, en_hp) - dmg))
            text = f"⚔️ {await get_mention(user.id)} нанес {dmg} урона"
        elif act == "heal":
            setattr(duel, me_hp, min(100, getattr(duel, me_hp) + random.randint(8, 20)))
            text = f"❤️ {await get_mention(user.id)} восстановил здоровье"
        elif act == "dodge":
            text = f"🛡 {await get_mention(user.id)} готовится уклониться"
        elif act == "aim":
            text = f"🎯 {await get_mention(user.id)} прицелился"
        elif act == "stone":
            if random.randint(1, 100) < 30:
                dmg = random.randint(5, 15)
                setattr(duel, en_hp, max(0, getattr(duel, en_hp) - dmg))
                text = f"🪨 Камень попал −{dmg}"
            else:
                text = "🪨 Камень промахнулся"
        # Проверка победы
        if duel.hp1 <= 0 or duel.hp2 <= 0:
            winner_id = user.id if getattr(duel, me_hp) > 0 else enemy
            loser_id = enemy if winner_id == user.id else user.id
            duel.status = "end"
            duel.p1 = winner_id
            duel.p2 = loser_id
            duel.hp1 = 100
            duel.hp2 = 0
            session.add(duel)
            await session.commit()
            await call.message.edit_text(
                f"🏆 Победитель: {await get_mention(winner_id)}\n"
                f"💀 Проиграл: {await get_mention(loser_id)}",
                parse_mode="HTML"
            )
            return await call.answer()
        duel.turn = enemy
        duel.last_turn_time = time.time()
        session.add(duel)
        await session.commit()
        await update_fight(call.bot, duel, text)
        await call.answer()