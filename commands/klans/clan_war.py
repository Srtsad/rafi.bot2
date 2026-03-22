from aiogram import Router, types, F
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import StatesGroup, State
from sqlalchemy import select
from database.models import Clan, ClanMember, ClanWar, User, async_session
import asyncio, random

CLAN_WAR_CHAT = "@rafi_clanwar"
CLAN_WAR_CHAT_LINK = "https://t.me/rafi_clanwar"
MAX_BATTLE_MEMBERS = 10

# =================================
# FSM для ввода репутации
# =================================
class ClanWarStates(StatesGroup):
    waiting_for_stake = State()
clan_war_router = Router()

# =================================
# ПОЛУЧИТЬ КЛАН ИГРОКА
# =================================
async def get_clan_of(user_id):
    async with async_session() as session:
        result = await session.execute(
            select(ClanMember).where(ClanMember.user_id == user_id)
        )
        member = result.scalars().first()
        return member.clan_id if member else None


# =================================
# СИЛА ИГРОКА
# =================================
async def get_strength(user_id):
    async with async_session() as session:
        result = await session.execute(
            select(User).where(User.user_id == user_id)
        )
        user = result.scalars().first()
        return user.exp if user else 0
# =================================
# ПОКАЗАТЬ БОЕВОЙ СОСТАВ (ник кликабельный, ID просто текст для копирования)
# =================================
@clan_war_router.message(F.text.lower() == "клан состав")
async def show_squad(message: types.Message):
    clan_id = await get_clan_of(message.from_user.id)
    if not clan_id:
        return await message.answer("❌ Вы не в клане")

    async with async_session() as session:
        clan = await session.get(Clan, clan_id)
        if not clan:
            return await message.answer("⚠️ Клан не найден")

        # Боевой состав
        result = await session.execute(
            select(ClanMember).where(
                ClanMember.clan_id == clan_id,
                ClanMember.battle_member == 1
            )
        )
        members = result.scalars().all()

        # Лидер
        result = await session.execute(
            select(ClanMember).where(
                ClanMember.clan_id == clan_id,
                ClanMember.rank >= 5
            )
        )
        leader = result.scalars().first()

        # Вставляем лидера первым
        if leader and leader not in members:
            members.insert(0, leader)

        # Подготовка списка
        members_with_data = []
        for m in members:
            result = await session.execute(
                select(User).where(User.user_id == m.user_id)
            )
            user = result.scalars().first()
            display_name = user.nickname if user and user.nickname else "Игрок"
            strength = await get_strength(m.user_id)
            members_with_data.append({
                "member": m,
                "display_name": display_name,
                "user_id": m.user_id,
                "strength": strength
            })

        # Лидер первым, остальные по силе
        if leader:
            others = [x for x in members_with_data if x["member"] != leader]
            others.sort(key=lambda x: x["strength"], reverse=True)
            members_with_data = [x for x in members_with_data if x["member"] == leader] + others
        else:
            members_with_data.sort(key=lambda x: x["strength"], reverse=True)

        total_strength = sum(x["strength"] for x in members_with_data)

        # Формируем текст
        text = f"🏰 Боевой состав клана «{clan.name}»\n━━━━━━━━━━━━━━━━━━━\n"
        for i, x in enumerate(members_with_data, 1):
            leader_emoji = "👑 " if x["member"] == leader else ""
            # Ник кликабельный, ID обычный текст (не ссылка)
            text += f"{i}. {leader_emoji}<a href='tg://user?id={x['user_id']}'>{x['display_name']}</a> | ID: <code>{x['user_id']}</code>\n"
            text += f"⚔ Сила: {x['strength']}\n"
            text += "───────────────────\n"

        text += f"💪 Общая сила клана: {total_strength}"

        await message.answer(text, parse_mode="HTML")
# =================================
# ДОБАВИТЬ В БОЕВОЙ СОСТАВ
# =================================
@clan_war_router.message(F.text.lower().startswith("состав принять"))
async def squad_add(message: types.Message):
    """
    Добавляет участника в боевой состав.
    Можно через ID: "состав принять 12345"
    Или через ответ на сообщение игрока
    """
    if message.reply_to_message:
        uid = message.reply_to_message.from_user.id
    else:
        parts = message.text.split()
        if len(parts) < 3:
            return await message.answer("⚠ Формат: состав принять ID или ответ на сообщение игрока")
        try:
            uid = int(parts[2])
        except ValueError:
            return await message.answer("⚠ ID должен быть числом")

    clan_id = await get_clan_of(message.from_user.id)
    if not clan_id:
        return await message.answer("❌ Вы не в клане")

    async with async_session() as session:
        # Проверка, лидер ли отправил команду
        result = await session.execute(
            select(ClanMember).where(
                ClanMember.user_id == message.from_user.id,
                ClanMember.clan_id == clan_id
            )
        )
        leader_member = result.scalars().first()
        if not leader_member or leader_member.rank < 5:
            return await message.answer("❌ Только лидер может менять состав")

        # Сколько уже в боевом составе
        result = await session.execute(
            select(ClanMember).where(
                ClanMember.clan_id == clan_id,
                ClanMember.battle_member == 1
            )
        )
        members = result.scalars().all()
        if len(members) >= MAX_BATTLE_MEMBERS:
            return await message.answer(f"❌ Лимит боевого состава: {MAX_BATTLE_MEMBERS} человек")

        # Проверка, есть ли игрок в клане
        result = await session.execute(
            select(ClanMember).where(
                ClanMember.user_id == uid,
                ClanMember.clan_id == clan_id
            )
        )
        target = result.scalars().first()
        if not target:
            return await message.answer("❌ Игрок не состоит в вашем клане")

        if target.battle_member == 1:
            return await message.answer("⚠ Игрок уже в боевом составе")

        target.battle_member = 1
        await session.commit()

        # Получаем ник через select по user_id
        result = await session.execute(select(User).where(User.user_id == uid))
        user = result.scalars().first()
        display_name = user.nickname if user and user.nickname else f"Игрок"

        await message.answer(f"✅ {display_name} добавлен в боевой состав")


# =================================
# КИК ИЗ БОЕВОГО СОСТАВА
# =================================
@clan_war_router.message(F.text.lower().startswith("состав кик"))
async def squad_kick(message: types.Message):
    """
    Убирает участника из боевого состава.
    Можно через ID: "состав кик 12345"
    Или через ответ на сообщение игрока
    """
    if message.reply_to_message:
        uid = message.reply_to_message.from_user.id
    else:
        parts = message.text.split()
        if len(parts) < 3:
            return await message.answer("⚠ Формат: состав кик ID или ответ на сообщение игрока")
        try:
            uid = int(parts[2])
        except ValueError:
            return await message.answer("⚠ ID должен быть числом")

    clan_id = await get_clan_of(message.from_user.id)
    if not clan_id:
        return await message.answer("❌ Вы не в клане")

    async with async_session() as session:
        # Проверка, лидер ли отправил команду
        result = await session.execute(
            select(ClanMember).where(
                ClanMember.user_id == message.from_user.id,
                ClanMember.clan_id == clan_id
            )
        )
        leader_member = result.scalars().first()
        if not leader_member or leader_member.rank < 5:
            return await message.answer("❌ Только лидер может менять состав")

        # Проверка, есть ли игрок в боевом составе
        result = await session.execute(
            select(ClanMember).where(
                ClanMember.user_id == uid,
                ClanMember.clan_id == clan_id
            )
        )
        target = result.scalars().first()
        if not target or target.battle_member == 0:
            return await message.answer("❌ Игрока нет в боевом составе")

        target.battle_member = 0
        await session.commit()

        # Получаем ник через select по user_id
        result = await session.execute(select(User).where(User.user_id == uid))
        user = result.scalars().first()
        display_name = user.nickname if user and user.nickname else f"Игрок"

        await message.answer(f"❌ {display_name} удалён из боевого состава")


# =================================
# ПОЛУЧИТЬ КЛАН И ИГРОКА
# =================================
async def get_clan_of(user_id):
    async with async_session() as session:
        result = await session.execute(
            select(ClanMember).where(ClanMember.user_id == user_id)
        )
        member = result.scalars().first()
        return member.clan_id if member else None

async def get_strength(user_id):
    async with async_session() as session:
        result = await session.execute(
            select(User).where(User.user_id == user_id)
        )
        user = result.scalars().first()
        return user.exp if user else 0

# =================================
# ВЫЗОВ КЛАНА С ПРОВЕРКОЙ НА СЕБЯ
# =================================
@clan_war_router.message(lambda m: m.text and m.text.lower().startswith("клан вызов"))
async def clan_call(message: types.Message, state: FSMContext):

    # проверка чата
    if not message.chat.username or message.chat.username != CLAN_WAR_CHAT.replace("@", ""):
        kb = InlineKeyboardMarkup(
            inline_keyboard=[
                [
                    InlineKeyboardButton(
                        text="⚔ Перейти в чат боев",
                        url=CLAN_WAR_CHAT_LINK
                    )
                ]
            ]
        )

        return await message.answer(
            "❌ Вызов клана можно отправлять только из чата боев",
            reply_markup=kb
        )

    parts = message.text.split()

    if len(parts) < 3:
        return await message.answer("Формат: клан вызов ID_клана")

    try:
        enemy_id = int(parts[2])
    except ValueError:
        return await message.answer("ID клана должен быть числом")

    clan_id = await get_clan_of(message.from_user.id)

    if not clan_id:
        return await message.answer("❌ Вы не в клане")

    if clan_id == enemy_id:
        return await message.answer("❌ Вы не можете вызвать свой клан на бой")

    async with async_session() as session:

        clan = await session.get(Clan, clan_id)
        enemy = await session.get(Clan, enemy_id)

        if not enemy:
            return await message.answer("❌ Клан не найден")

        result = await session.execute(
            select(ClanMember).where(
                ClanMember.user_id == message.from_user.id,
                ClanMember.clan_id == clan_id
            )
        )

        leader_self = result.scalars().first()

        if not leader_self or leader_self.rank < 5:
            return await message.answer("❌ Только лидер может бросать вызов")

        # 🔥 считаем сколько раз на клан нападали
        enemy.attacked_by = (enemy.attacked_by or 0) + 1

        await session.commit()

        await state.update_data(
            clan_id=clan_id,
            enemy_id=enemy_id
        )

        await message.answer("💰 Введите количество репутации для ставки:")

        await state.set_state(ClanWarStates.waiting_for_stake)
# =================================
# ОБРАБОТКА ВВОДА СТАВКИ
# =================================
@clan_war_router.message(ClanWarStates.waiting_for_stake)
async def process_stake(message: types.Message, state: FSMContext):
    try:
        stake = int(message.text)
    except ValueError:
        return await message.answer("❌ Введите число репутации")

    data = await state.get_data()
    clan_id = data['clan_id']
    enemy_id = data['enemy_id']

    async with async_session() as session:
        clan = await session.get(Clan, clan_id)
        enemy = await session.get(Clan, enemy_id)

        if clan.rating < stake:
            await state.clear()
            return await message.answer("❌ У вашего клана недостаточно репутации")
        if enemy.rating < stake:
            await state.clear()
            return await message.answer("❌ У вражеского клана недостаточно репутации")

        war = ClanWar(attacker_id=clan_id, defender_id=enemy_id, status="pending", money_stake=stake)
        session.add(war)
        await session.commit()

        kb = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text=f"Принять бой на {stake} репутации", callback_data=f"war_accept_{war.id}")],
            [InlineKeyboardButton(text="❌ Отказаться", callback_data=f"war_refuse_{war.id}")]
        ])

        try:
            await message.bot.send_message(enemy.owner_id,
                f"⚔ Клан {clan.name} вызывает ваш клан {enemy.name}!\nСтавка: {stake} репутации",
                reply_markup=kb
            )
        except:
            await state.clear()
            return await message.answer("❌ Не удалось уведомить лидера противника в ЛС")

        await message.answer(f"✅ Вызов отправлен лидеру клана {enemy.name} в ЛС. Ожидание решения...")
        await state.clear()

# =================================
# ОТКАЗ С ПОТЕРЕЙ РЕПУТАЦИИ + УВЕДОМЛЕНИЯ
# =================================
@clan_war_router.callback_query(lambda c: c.data.startswith("war_refuse"))
async def refuse(call: types.CallbackQuery):
    war_id = int(call.data.split("_")[2])

    async with async_session() as session:
        war = await session.get(ClanWar, war_id)
        if not war or war.status != "pending":
            return await call.answer("❌ Бой не найден")

        war.status = "refused"

        attacker_clan = await session.get(Clan, war.attacker_id)
        defender_clan = await session.get(Clan, war.defender_id)

        penalty = int(defender_clan.rating * 0.05)
        defender_clan.rating = max(0, defender_clan.rating - penalty)

        await session.commit()

        await call.message.answer(
            f"❌ Клан {defender_clan.name} отказался от боя.\n"
            f"⚠ Потеря репутации: {penalty}"
        )

        # получаем всех участников обоих кланов
        atk_members = (await session.execute(
            select(ClanMember).where(ClanMember.clan_id == attacker_clan.id)
        )).scalars().all()

        def_members = (await session.execute(
            select(ClanMember).where(ClanMember.clan_id == defender_clan.id)
        )).scalars().all()

        # уведомление клану который ОТКАЗАЛСЯ
        for m in def_members:
            try:
                await call.bot.send_message(
                    m.user_id,
                    f"❌ Ваш клан {defender_clan.name} отказался принять бой "
                    f"против клана {attacker_clan.name}.\n"
                    f"⚠ Клан потерял {penalty} репутации."
                )
            except:
                pass

        # уведомление клану который НАПАЛ
        for m in atk_members:
            try:
                await call.bot.send_message(
                    m.user_id,
                    f"⚔ Клан {defender_clan.name} отказался принять бой.\n"
                    f"🏳 Победа без боя."
                )
            except:
                pass

        await call.answer()
# =================================
# ПРИНЯТЬ БОЙ
# =================================
@clan_war_router.callback_query(lambda c: c.data.startswith("war_accept"))
async def accept(call: types.CallbackQuery):

    # СРАЗУ отвечаем Telegram
    await call.answer()

    war_id = int(call.data.split("_")[2])

    async with async_session() as session:

        war = await session.get(ClanWar, war_id)

        if not war or war.status != "pending":
            return await call.message.answer("❌ Бой не найден")

        war.status = "accepted"

        attacker_clan = await session.get(Clan, war.attacker_id)
        defender_clan = await session.get(Clan, war.defender_id)

        attacker_clan.attacks_made = (attacker_clan.attacks_made or 0) + 1

        await session.commit()

        await call.message.answer(
            f"⚔ Бой подтверждён!\n"
            f"{attacker_clan.name} ⚔ {defender_clan.name}\n"
            f"⏳ Через 10 секунд начнётся бой..."
        )

    # задержка после ответа Telegram
    await asyncio.sleep(10)

    await clan_battle(
        war.attacker_id,
        war.defender_id,
        war.money_stake,
        call.bot
    )
# =================================
# ЛОГИКА БОЯ С 10 СОБЫТИЯМИ
# =================================
async def clan_battle(attacker_id, defender_id, stake, bot):
    async with async_session() as session:
        atk_members = (await session.execute(
            select(ClanMember).where(ClanMember.clan_id==attacker_id, ClanMember.battle_member==1)
        )).scalars().all()
        def_members = (await session.execute(
            select(ClanMember).where(ClanMember.clan_id==defender_id, ClanMember.battle_member==1)
        )).scalars().all()

        if not atk_members or not def_members:
            await bot.send_message(CLAN_WAR_CHAT, "❌ Бой не может состояться — у одного из кланов нет участников в боевом составе")
            return

        atk_power = sum([await get_strength(m.user_id) for m in atk_members])
        def_power = sum([await get_strength(m.user_id) for m in def_members])

        attacker_clan = await session.get(Clan, attacker_id)
        defender_clan = await session.get(Clan, defender_id)

        await bot.send_message(CLAN_WAR_CHAT, f"⚔ Бой начинается!\nКланы: {attacker_clan.name} vs {defender_clan.name}\nПодготовка...")
        await asyncio.sleep(5)

        # 10 рандомных событий + иногда без события
        events = [
            "🌩 Гроза снизила силы обеих сторон (-5%)",
            "🏹 Засада усилила слабую сторону (+7%)",
            "👑 Боевой дух поднял боевой потенциал (+10%)",
            "🌀 Шторм и ветер мешают боям (-3%)",
            "🔥 Огонь на поле боя усиливает атакующих (+5%)",
            "💨 Ураган сносит щиты защитников (-4%)",
            "⚡ Молния ударила в центр поля, обе стороны потрясло (-2%)",
            "🌫 Туман скрывает движения, бой замедлен (-1%)",
            "🌪 Вихрь разрушает оборону (-3%)",
            "🛡 Защитные укрепления сдерживают удар (+4%)",
            ""  # пустое событие
        ]

        for i in range(3):
            evt = random.choice(events)
            if evt:
                # случайное изменение сил
                percent = random.randint(1,10)
                if "снизила" in evt or "мешают" in evt or "сносит" in evt:
                    atk_power = int(atk_power * (1 - percent/100))
                    def_power = int(def_power * (1 - percent/100))
                else:
                    if atk_power < def_power:
                        atk_power = int(atk_power * (1 + percent/100))
                    else:
                        def_power = int(def_power * (1 + percent/100))
                await bot.send_message(CLAN_WAR_CHAT, f"⚡ Событие боя: {evt}")
            await asyncio.sleep(3)

        await bot.send_message(CLAN_WAR_CHAT, f"🔹 Счёт сил:\n{attacker_clan.name}: {atk_power}\n{defender_clan.name}: {def_power}")
        await asyncio.sleep(2)

        if atk_power == def_power:
            tie = True
            result_text = f"⚔ НИЧЬЯ!\nАтака: {atk_power}\nЗащита: {def_power}\nРепутация возвращается к кланам."
        else:
            tie = False
            winner_id = attacker_id if atk_power > def_power else defender_id
            loser_id = defender_id if winner_id == attacker_id else attacker_id
            winner_clan = await session.get(Clan, winner_id)
            loser_clan = await session.get(Clan, loser_id)

            winner_clan.rating += stake
            loser_clan.rating -= stake
            winner_clan.wins += 1
            loser_clan.losses += 1
            await session.commit()

            result_text = f"🔥 ПОБЕДА!\n🏆 Победитель: {winner_clan.name}\n💀 Проигравший: {loser_clan.name}\n⚡ Счёт сил: {atk_power} vs {def_power}\n💰 Репутация: {stake}"

        await bot.send_message(CLAN_WAR_CHAT, result_text)

        for m in atk_members + def_members:
            try:
                if not tie:
                    if m.clan_id == winner_id:
                        await bot.send_message(m.user_id, f"🏆 Победа!\n{result_text}")
                    else:
                        await bot.send_message(m.user_id, f"💀 Поражение...\n{result_text}")
                else:
                    await bot.send_message(m.user_id, f"⚔ Ничья!\n{result_text}")
            except:
                continue
