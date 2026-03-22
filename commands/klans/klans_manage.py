# Файл: commands/klans/klans_commands_db.py
from aiogram import Router
from aiogram import F, types
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from sqlalchemy import select, func
from database.models import async_session, User, Clan, ClanMember

klans_manage_router = Router()

# ==========================
# ВСПОМОГАТЕЛЬНЫЕ ФУНКЦИИ
# ==========================

async def get_clan_by_player(user_id: int):
    async with async_session() as session:
        result = await session.execute(
            select(Clan)
            .select_from(Clan)
            .join(ClanMember, ClanMember.clan_id == Clan.id)
            .where(ClanMember.user_id == user_id)
        )
        clan = result.scalars().first()
        return clan

async def is_owner(user_id: int, clan: Clan):
    return clan.owner_id == user_id

async def ensure_settings(clan: Clan):
    if clan.settings is None:
        clan.settings = {
            "invite": 5,
            "kick": 4,
            "ranks": 4,
            "withdraw": 5,
            "rob": 5,
            "war": 4,
            "rename": 3
        }
    if not clan.type:
        clan.type = "открытый"
    if clan.money is None:
        clan.money = 0
    # members_rank храним через ClanMember.rank
    return clan

async def can_do(user_id: int, clan: Clan, action: str):
    clan = await ensure_settings(clan)
    async with async_session() as session:
        result = await session.execute(
            select(ClanMember).where(ClanMember.clan_id == clan.id, ClanMember.user_id == user_id)
        )
        member = result.scalars().first()
        user_rank = member.rank if member else 1
        required_rank = clan.settings.get(action, 5)
        return user_rank >= required_rank

def rank_name(rank):
    names = {1: "Малый", 2: "Младший", 3: "Старший", 4: "Заместитель", 5: "Глава"}
    return names.get(rank, "Неизвестно")

# ==========================
# ТОП КЛАНОВ
# ==========================
@klans_manage_router.message(F.text.lower().contains("клан топ"))
async def clan_top(message: types.Message):
    async with async_session() as session:
        result = await session.execute(select(Clan))
        clans = result.scalars().all()

    if not clans:
        return await message.answer("⚠️ Кланов пока нет")

    top = sorted(clans, key=lambda c: c.rating or 0, reverse=True)[:10]

    lines = ["🏆 ТОП 10 КЛАНОВ", "━━━━━━━━━━━━━━━━━━━"]
    medals = ["🥇", "🥈", "🥉"]

    for i, c in enumerate(top, 1):
        medal = medals[i-1] if i <= 3 else "⭐"
        async with async_session() as session:
            result = await session.execute(select(ClanMember).where(ClanMember.clan_id == c.id))
            members = result.scalars().all()
            member_count = len(members)

        lines.append(
            f"{medal} {i}. {c.name}\n"
            f"📊 Рейтинг: {c.rating or 0}\n"
            f"👥 Участников: {member_count}\n"
            f"───────────────────"
        )

    await message.answer("\n".join(lines))

# ==========================
# СОЗДАТЬ КЛАН
# ==========================
@klans_manage_router.message(F.text.lower().startswith("клан создать"))
async def clan_create(message: types.Message):
    parts = message.text.split(maxsplit=2)
    if len(parts) < 3:
        return await message.answer("⚠️ Использование: клан создать [название]")

    name = parts[2].strip()
    async with async_session() as session:
        result = await session.execute(select(User).where(User.user_id == message.from_user.id))
        player = result.scalars().first()

        if player.clan_id:
            return await message.answer("⚠️ Вы уже в клане")

        clan = Clan(
            name=name,
            owner_id=message.from_user.id,
            type="открытый",
            money=0,
            rating=0
        )
        session.add(clan)
        await session.commit()

        member = ClanMember(
            clan_id=clan.id,
            user_id=message.from_user.id,
            rank=5
        )
        session.add(member)

        player.clan_id = clan.id
        session.add(player)
        await session.commit()

    await message.answer(f"🏰 Клан '{name}' создан! ID: {clan.id}")

# ==========================
# ПРИГЛАСИТЬ В КЛАН
# ==========================
@klans_manage_router.message(F.text.lower().startswith("клан пригласить"))
async def clan_invite(message: types.Message):
    from utils.helpers import get_player
    from database.models import async_session, Clan, ClanMember
    from sqlalchemy import select
    from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

    target_user = None
    target_id = None

    # --- через ответ на сообщение ---
    if message.reply_to_message:
        target_id = message.reply_to_message.from_user.id
        target_user = await get_player(
            target_id,
            message.reply_to_message.from_user.first_name,
            f"@{message.reply_to_message.from_user.username}" if message.reply_to_message.from_user.username else None
        )
    else:
        # --- через id в команде: клан пригласить [user_id] ---
        parts = message.text.split()
        if len(parts) < 3:
            return await message.answer("⚠️ Использование: клан пригласить [user_id] или ответ на сообщение")
        try:
            target_id = int(parts[2])
        except ValueError:
            return await message.answer("⚠️ Укажите корректный user_id")
        target_user = await get_player(target_id)

    if not target_user:
        return await message.answer("⚠️ Игрок не найден в базе")

    # --- получаем клан приглашающего ---
    sender_user = await get_player(
        message.from_user.id,
        message.from_user.first_name,
        f"@{message.from_user.username}" if message.from_user.username else None
    )
    async with async_session() as session:
        result = await session.execute(select(ClanMember).where(ClanMember.user_id == sender_user.user_id))
        member = result.scalars().first()
        if not member:
            return await message.answer("⚠️ Вы не состоите в клане")
        result = await session.execute(select(Clan).where(Clan.id == member.clan_id))
        clan = result.scalars().first()
        if not clan:
            return await message.answer("⚠️ Клан не найден")

    # --- проверка прав на приглашение ---
    if member.rank < 2:
        return await message.answer("⚠️ Ваш ранг не позволяет приглашать")

    # --- проверяем, что игрок не в клане ---
    async with async_session() as session:
        result = await session.execute(select(ClanMember).where(ClanMember.user_id == target_user.user_id))
        target_member = result.scalars().first()
        if target_member:
            return await message.answer("⚠️ Игрок уже состоит в клане")

    # --- формируем кнопки приглашения ---
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="✅ Принять", callback_data=f"clan_accept:{clan.id}:{target_user.user_id}"),
                InlineKeyboardButton(text="❌ Отказаться", callback_data=f"clan_decline:{clan.id}:{target_user.user_id}")
            ]
        ]
    )

    # --- отправка приглашения ---
    try:
        await message.bot.send_message(
            target_user.user_id,
            f"📩 Вас пригласили в клан 🏰 '{clan.name}'\nПринять приглашение?",
            reply_markup=keyboard
        )
    except Exception:
        return await message.answer("⚠️ Не удалось отправить приглашение (игрок не начал чат с ботом)")

    await message.answer("✅ Приглашение отправлено игроку")
# ==========================
# ВСТУПИТЬ В КЛАН
# ==========================
@klans_manage_router.message(F.text.lower().startswith("клан вступить"))
async def clan_join(message: types.Message):
    parts = message.text.split()
    if len(parts) < 3:
        return await message.answer("⚠️ Использование: клан вступить [ID клана]")

    clan_id = int(parts[2])
    async with async_session() as session:
        clan = await session.get(Clan, clan_id)
        if not clan:
            return await message.answer("⚠️ Клан не найден")

        result = await session.execute(select(User).where(User.user_id == message.from_user.id))
        player = result.scalars().first()
        if player.clan_id:
            return await message.answer("⚠️ Вы уже в клане")

        # Проверка закрытого клана
        if clan.type == "закрытый":
            return await message.answer("⚠️ Клан закрытый, нужно приглашение")

        member = ClanMember(clan_id=clan.id, user_id=message.from_user.id, rank=1)
        session.add(member)
        player.clan_id = clan.id
        session.add(player)
        await session.commit()

    await message.answer(f"🏰 Вы вступили в клан '{clan.name}'")

# ==========================
# CALLBACK: ПРИНЯТЬ / ОТКЛОНИТЬ ПРИГЛАШЕНИЕ
# ==========================
@klans_manage_router.callback_query(F.data.startswith("clan_accept"))
async def clan_accept(query: types.CallbackQuery):
    clan_id = int(query.data.split(":")[1])
    async with async_session() as session:
        clan = await session.get(Clan, clan_id)
        if not clan:
            await query.answer("⚠️ Клан больше не существует", show_alert=True)
            return

        result = await session.execute(select(User).where(User.user_id == query.from_user.id))
        player = result.scalars().first()
        if player.clan_id:
            await query.answer("⚠️ Вы уже в клане", show_alert=True)
            return

        member = ClanMember(clan_id=clan.id, user_id=query.from_user.id, rank=1)
        session.add(member)
        player.clan_id = clan.id
        session.add(player)
        await session.commit()

    await query.message.edit_text(f"✅ Вы вступили в клан '{clan.name}'")
    await query.answer("Вы успешно вступили в клан")

@klans_manage_router.callback_query(F.data.startswith("clan_decline"))
async def clan_decline(query: types.CallbackQuery):
    await query.message.edit_text("⚠️ Вы отклонили приглашение в клан")
    await query.answer()

# ==========================
# ВЫЙТИ ИЗ КЛАНА
# ==========================
@klans_manage_router.message(F.text.lower().contains("клан выйти"))
async def clan_leave(message: types.Message):
    from utils.helpers import get_player
    from database.models import async_session, Clan, ClanMember, User
    from sqlalchemy import select

    # --- получаем игрока через reply или id ---
    if message.reply_to_message:
        target_id = message.reply_to_message.from_user.id
        player_user = await get_player(
            target_id,
            message.reply_to_message.from_user.first_name,
            f"@{message.reply_to_message.from_user.username}" if message.reply_to_message.from_user.username else None
        )
    else:
        # если просто пишем "клан выйти", выходим за собой
        target_id = message.from_user.id
        player_user = await get_player(
            target_id,
            message.from_user.first_name,
            f"@{message.from_user.username}" if message.from_user.username else None
        )

    if not player_user:
        return await message.answer("⚠️ Игрок не найден в базе")

    async with async_session() as session:
        # --- получаем клан игрока ---
        result = await session.execute(select(ClanMember).where(ClanMember.user_id == player_user.user_id))
        member = result.scalars().first()
        if not member:
            return await message.answer("⚠️ Вы не состоите в клане")

        result = await session.execute(select(Clan).where(Clan.id == member.clan_id))
        clan = result.scalars().first()
        if not clan:
            return await message.answer("⚠️ Клан не найден")

        # --- проверка, не владелец ли ---
        if clan.owner_id == player_user.user_id:
            return await message.answer("⚠️ Глава не может выйти, передайте клан другому")

        # --- удаляем из clan_members ---
        await session.delete(member)

        # --- обнуляем clan_id у игрока ---
        result = await session.execute(select(User).where(User.user_id == player_user.user_id))
        user_record = result.scalars().first()
        if user_record:
            user_record.clan_id = None
            session.add(user_record)

        await session.commit()

    await message.answer("👞 Вы вышли из клана")
# ==========================
# ИСКЛЮЧИТЬ ИЗ КЛАНА
# ==========================
@klans_manage_router.message(F.text.lower().startswith("клан кик"))
async def clan_kick(message: types.Message):
    from utils.helpers import get_player
    from database.models import async_session, Clan, ClanMember, User
    from sqlalchemy import select

    # --- получаем target через reply или по ID ---
    if message.reply_to_message:
        target_id = message.reply_to_message.from_user.id
        target_user = await get_player(
            target_id,
            message.reply_to_message.from_user.first_name,
            f"@{message.reply_to_message.from_user.username}" if message.reply_to_message.from_user.username else None
        )
        if not target_user:
            return await message.answer("⚠️ Игрок не найден в базе")
    else:
        parts = message.text.split()
        if len(parts) < 3:
            return await message.answer("⚠️ Использование: клан кик [user_id] или reply на игрока")
        try:
            target_id = int(parts[2])
        except ValueError:
            return await message.answer("⚠️ ID должен быть числом")
        target_user = await get_player(target_id)
        if not target_user:
            return await message.answer("⚠️ Игрок не найден в базе")

    async with async_session() as session:
        # --- получаем клан того, кто кидает ---
        result = await session.execute(select(ClanMember).where(ClanMember.user_id == message.from_user.id))
        member = result.scalars().first()
        if not member:
            return await message.answer("⚠️ Вы не в клане")
        result = await session.execute(select(Clan).where(Clan.id == member.clan_id))
        clan = result.scalars().first()
        if not clan:
            return await message.answer("⚠️ Клан не найден")

        # --- проверка прав: только владелец или ранги ≥ 3 ---
        if message.from_user.id != clan.owner_id and member.rank < 3:
            return await message.answer("⚠️ Ваш ранг не позволяет исключать игроков")

        # --- проверка, что target в клане ---
        result = await session.execute(select(ClanMember).where(ClanMember.user_id == target_id, ClanMember.clan_id == clan.id))
        target_member = result.scalars().first()
        if not target_member:
            return await message.answer("⚠️ Игрок не состоит в клане")

        # --- проверка, что не глава ---
        if target_id == clan.owner_id:
            return await message.answer("⚠️ Нельзя исключить главу клана")

        # --- удаляем из clan_members и обнуляем clan_id у игрока ---
        await session.delete(target_member)
        result = await session.execute(select(User).where(User.user_id == target_id))
        target_record = result.scalars().first()
        if target_record:
            target_record.clan_id = None
            session.add(target_record)

        await session.commit()

    await message.answer(f"👞 Игрок {target_user.user_id} исключён из клана")

# ==========================
# ПОВЫСИТЬ / ПОНИЗИТЬ
# ==========================
@klans_manage_router.message(F.text.lower().startswith("клан повысить"))
async def clan_promote(message: types.Message):
    from database.models import async_session, Clan, ClanMember, User
    from sqlalchemy import select

    # --- получаем target через reply или по ID ---
    if message.reply_to_message:
        target_id = message.reply_to_message.from_user.id
    else:
        parts = message.text.split()
        if len(parts) < 3:
            return await message.answer("⚠️ Использование: клан повысить [ID] или reply на игрока")
        try:
            target_id = int(parts[2])
        except ValueError:
            return await message.answer("⚠️ ID должен быть числом")

    # --- ранги ---
    rank_map = {1: "Малый", 2: "Младший", 3: "Старший", 4: "Заместитель", 5: "Глава"}

    async with async_session() as session:
        # получаем клан и участников
        result = await session.execute(select(ClanMember).where(ClanMember.user_id == message.from_user.id))
        my_member = result.scalar_one_or_none()
        if not my_member:
            return await message.answer("⚠️ Вы не в клане")
        result = await session.execute(select(Clan).where(Clan.id == my_member.clan_id))
        clan = result.scalar_one_or_none()
        if not clan:
            return await message.answer("⚠️ Клан не найден")
        result = await session.execute(select(ClanMember).where(ClanMember.user_id == target_id, ClanMember.clan_id == clan.id))
        target_member = result.scalar_one_or_none()
        if not target_member:
            return await message.answer("⚠️ Игрок не в клане")

        # проверка прав
        if my_member.rank <= target_member.rank or my_member.rank < 4:
            return await message.answer("⚠️ Вы не можете повысить этого игрока")
        if target_member.rank >= 4:
            return await message.answer("⚠️ Максимальный ранг для повышения — 4 (кроме главы)")

        # повышение
        target_member.rank += 1
        session.add(target_member)
        await session.commit()

    await message.answer(f"✅ Игрок повышен до {rank_map.get(target_member.rank, 'Неизвестно')}")


@klans_manage_router.message(F.text.lower().startswith("клан понизить"))
async def clan_demote(message: types.Message):
    from database.models import async_session, Clan, ClanMember, User
    from sqlalchemy import select

    # --- получаем target через reply или по ID ---
    if message.reply_to_message:
        target_id = message.reply_to_message.from_user.id
    else:
        parts = message.text.split()
        if len(parts) < 3:
            return await message.answer("⚠️ Использование: клан понизить [ID] или reply на игрока")
        try:
            target_id = int(parts[2])
        except ValueError:
            return await message.answer("⚠️ ID должен быть числом")

    # --- ранги ---
    rank_map = {1: "Малый", 2: "Младший", 3: "Старший", 4: "Заместитель", 5: "Глава"}

    async with async_session() as session:
        result = await session.execute(select(ClanMember).where(ClanMember.user_id == message.from_user.id))
        my_member = result.scalar_one_or_none()
        if not my_member:
            return await message.answer("⚠️ Вы не в клане")
        result = await session.execute(select(Clan).where(Clan.id == my_member.clan_id))
        clan = result.scalar_one_or_none()
        if not clan:
            return await message.answer("⚠️ Клан не найден")
        result = await session.execute(select(ClanMember).where(ClanMember.user_id == target_id, ClanMember.clan_id == clan.id))
        target_member = result.scalar_one_or_none()
        if not target_member:
            return await message.answer("⚠️ Игрок не в клане")

        # проверка прав
        if my_member.rank <= target_member.rank or my_member.rank < 4:
            return await message.answer("⚠️ Вы не можете понизить этого игрока")
        if target_member.rank <= 1:
            return await message.answer("⚠️ Минимальный ранг 1")

        # понижение
        target_member.rank -= 1
        session.add(target_member)
        await session.commit()

    await message.answer(f"✅ Игрок понижен до {rank_map.get(target_member.rank, 'Неизвестно')}")
# ==========================
# ПЕРЕДАТЬ ГЛАВУ (с подтверждением)
# ==========================
@klans_manage_router.message(F.text.lower().startswith("клан передать"))
async def clan_transfer(message: types.Message):
    from database.models import async_session, Clan, ClanMember
    from sqlalchemy import select
    from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

    # --- получаем target через reply или по ID ---
    if message.reply_to_message:
        target_id = message.reply_to_message.from_user.id
    else:
        parts = message.text.split()
        if len(parts) < 3:
            return await message.answer("⚠️ Использование: клан передать [ID] или reply на игрока")
        try:
            target_id = int(parts[2])
        except ValueError:
            return await message.answer("⚠️ ID должен быть числом")

    async with async_session() as session:
        # --- получаем клан текущего игрока ---
        result = await session.execute(select(ClanMember).where(ClanMember.user_id == message.from_user.id))
        my_member = result.scalar_one_or_none()
        if not my_member:
            return await message.answer("⚠️ Вы не в клане")
        result = await session.execute(select(Clan).where(Clan.id == my_member.clan_id))
        clan = result.scalar_one_or_none()
        if not clan:
            return await message.answer("⚠️ Клан не найден")

        # --- проверяем, что отправитель глава ---
        if clan.owner_id != message.from_user.id:
            return await message.answer("⚠️ Только глава может передать клан")

        # --- получаем target_member ---
        result = await session.execute(select(ClanMember).where(
            ClanMember.user_id == target_id, ClanMember.clan_id == clan.id
        ))
        target_member = result.scalar_one_or_none()
        if not target_member:
            return await message.answer("⚠️ Игрок не в клане")

    # --- создаём клавиатуру подтверждения ---
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(
            text="✅ Подтвердить передачу",
            callback_data=f"clan_transfer_confirm:{clan.id}:{target_id}"
        )],
        [InlineKeyboardButton(
            text="❌ Отмена",
            callback_data=f"clan_transfer_cancel:{clan.id}"
        )]
    ])

    await message.answer(
        f"⚠ Вы собираетесь передать клан '{clan.name}' игроку <code>{target_id}</code>.\n"
        f"Нажмите ✅ для подтверждения или ❌ для отмены.",
        reply_markup=keyboard
    )


# ==================================================
# CALLBACK: Подтверждение передачи клана
# ==================================================
@klans_manage_router.callback_query(F.data.startswith("clan_transfer_confirm:"))
async def confirm_clan_transfer(call):
    from database.models import async_session, Clan, ClanMember
    from sqlalchemy import select

    parts = call.data.split(":")
    clan_id = int(parts[1])
    target_id = int(parts[2])
    user_id = call.from_user.id

    async with async_session() as session:
        # --- получаем клан ---
        result = await session.execute(select(Clan).where(Clan.id == clan_id))
        clan = result.scalar_one_or_none()
        if not clan:
            return await call.answer("⚠️ Клан не найден", show_alert=True)

        if clan.owner_id != user_id:
            return await call.answer("⚠️ Только глава может передать клан", show_alert=True)

        # --- получаем участников ---
        result = await session.execute(select(ClanMember).where(
            ClanMember.user_id.in_([user_id, target_id]),
            ClanMember.clan_id == clan_id
        ))
        members = result.scalars().all()
        if len(members) != 2:
            return await call.answer("⚠️ Ошибка участников", show_alert=True)

        # --- передаем клан ---
        clan.owner_id = target_id
        session.add(clan)

        # --- обновляем ранги ---
        for m in members:
            if m.user_id == user_id:
                m.rank = 4
            else:
                m.rank = 5
            session.add(m)

        await session.commit()

    await call.message.edit_text("👑 Клан успешно передан новому владельцу")
    await call.answer()


# ==================================================
# CALLBACK: Отмена передачи клана
# ==================================================
@klans_manage_router.callback_query(F.data.startswith("clan_transfer_cancel:"))
async def cancel_clan_transfer(call):
    await call.message.edit_text("❌ Передача клана отменена")
    await call.answer()
# ==========================
# КАЗНА КЛАНА
# ==========================
@klans_manage_router.message(F.text.lower().startswith("клан казна"))
async def clan_treasury(message: types.Message):
    from database.models import Clan, ClanMember, async_session
    from utils.helpers import get_player

    parts = message.text.lower().split()
    user_id = message.from_user.id

    async with async_session() as session:

        # Получаем участника клана
        result = await session.execute(
            select(ClanMember).where(ClanMember.user_id == user_id)
        )
        member = result.scalars().first()
        if not member:
            return await message.answer("⚠️ Вы не состоите в клане")

        # Получаем клан
        result = await session.execute(
            select(Clan).where(Clan.id == member.clan_id)
        )
        clan = result.scalars().first()
        if not clan:
            return await message.answer("⚠️ Клан не найден")

        # Получаем игрока
        player = await get_player(user_id)

        # Показать баланс
        if len(parts) == 2:
            return await message.answer(f"💰 В казне клана: {clan.money}$")

        # ======================
        # СНЯТЬ ДЕНЬГИ
        # ======================
        if parts[2] == "снять":

            if member.rank < 4:
                return await message.answer("⚠️ Ваш ранг не позволяет снимать с казны")

            if len(parts) < 4:
                return await message.answer("⚠️ Использование: клан казна снять [сумма/всё]")

            # снять всё
            if parts[3] in ["всё", "все", "all"]:
                amount = clan.money

                if amount <= 0:
                    return await message.answer("⚠️ В казне нет денег")

                clan.money = 0
                player.money += amount

            else:
                try:
                    amount = int(parts[3])
                except ValueError:
                    return await message.answer("⚠️ Сумма должна быть числом")

                if amount <= 0:
                    return await message.answer("⚠️ Сумма должна быть больше 0")

                if clan.money < amount:
                    return await message.answer("⚠️ В казне недостаточно денег")

                clan.money -= amount
                player.money += amount

            session.add(clan)
            session.add(player)
            await session.commit()

            return await message.answer(f"💰 Вы сняли {amount}$ из казны")

        # ======================
        # ПОЛОЖИТЬ ВСЁ
        # ======================
        if parts[2] in ["всё", "все", "all"]:

            amount = player.money

            if amount <= 0:
                return await message.answer("⚠️ У вас нет денег")

            player.money = 0
            clan.money += amount

            session.add(player)
            session.add(clan)
            await session.commit()

            return await message.answer(f"💰 Вы положили {amount}$ в казну клана")

        # ======================
        # ПОЛОЖИТЬ СУММУ
        # ======================
        try:
            amount = int(parts[2])
        except ValueError:
            return await message.answer("⚠️ Сумма должна быть числом")

        if amount <= 0:
            return await message.answer("⚠️ Сумма должна быть больше 0")

        if player.money < amount:
            return await message.answer("⚠️ Недостаточно денег")

        player.money -= amount
        clan.money += amount

        session.add(player)
        session.add(clan)
        await session.commit()

        await message.answer(f"💰 Вы внесли {amount}$ в казну клана")
# ==========================
# НАСТРОЙКИ КЛАНА
# ==========================
@klans_manage_router.message(F.text.lower().startswith("клан настройки"))
async def clan_settings(message: types.Message):
    from database.models import async_session
    from utils.helpers import get_clan_by_player, is_owner

    parts = message.text.lower().split()

    # --- получаем клан игрока ---
    clan = await get_clan_by_player(message.from_user.id)
    if not clan:
        return await message.answer("⚠️ Вы не в клане")

    # --- настройки по умолчанию ---
    if not getattr(clan, "settings", None) or not clan.settings:
        clan.settings = {
            "invite": 4,
            "kick": 4,
            "ranks": 4,
            "withdraw": 4,
            "rob": 4,
            "war": 4,
            "rename": 4
        }
        async with async_session() as session:
            session.add(clan)
            await session.commit()
            await session.refresh(clan)

    s = clan.settings

    # --- показать настройки ---
    if len(parts) == 2:
        text = (
            f"{clan.name}, текущие настройки клана:\n"
            f"[📥] Приглашение: [👑] {s.get('invite', 4)}\n"
            f"[💢] Кик: [👑] {s.get('kick', 4)}\n"
            f"[🔰] Управления: [👑] {s.get('ranks', 4)}\n"
            f"[💵] Снимать с казны: [👑] {s.get('withdraw', 4)}\n"
            #f"[💰] Ограбление: [👑] {s.get('rob', 4)}\n"
            #f"[⚔] Война: [👑] {s.get('war', 4)}\n"
            f"[✏️] Изменять название: [👑] {s.get('rename', 4)}\n"
            f"Тип клана: {clan.type}"
        )
        return await message.answer(text)

    # --- проверка главы ---
    if not await is_owner(message.from_user.id, clan):
        return await message.answer("⚠️ Только глава может менять настройки")

    key_map = {
        "приглашение": "invite",
        "кик": "kick",
        "ранги": "ranks",
        "казна": "withdraw",
        "ограбление": "rob",
        "война": "war",
        "название": "rename",
        "тип": "type"
    }

    if len(parts) < 4 or parts[2] not in key_map:
        return await message.answer("⚠️ Неверная настройка")

    key = key_map[parts[2]]

    async with async_session() as session:

        if key == "type":
            if parts[3] not in ["открытый", "закрытый"]:
                return await message.answer("⚠️ Тип клана: открытый / закрытый")
            clan.type = parts[3]

        else:
            try:
                lvl = int(parts[3])
            except:
                return await message.answer("⚠️ Укажите уровень 1-4")

            if lvl < 1 or lvl > 4:
                return await message.answer("⚠️ Уровень должен быть 1-4")

            clan.settings[key] = lvl

        session.add(clan)
        await session.commit()
        await session.refresh(clan)

    await message.answer("✅ Настройка изменена")
# ==========================
# ПЕРЕИМЕНОВАНИЕ КЛАНА
# ==========================
@klans_manage_router.message(F.text.lower().startswith("клан название"))
async def clan_rename(message: types.Message):
    parts = message.text.split(maxsplit=2)
    if len(parts) < 3:
        return await message.answer("⚠️ Использование: клан название [новое название]")

    async with async_session() as session:
        clan = await get_clan_by_player(message.from_user.id)
        if not clan:
            return await message.answer("⚠️ Вы не в клане")

        if not await can_do(message.from_user.id, clan, "rename"):
            return await message.answer("⚠️ Ваш ранг не позволяет менять название")

        clan.name = parts[2].strip()
        session.add(clan)
        await session.commit()
        await message.answer(f"✅ Название клана изменено на '{clan.name}'")

# ==========================
# УДАЛЕНИЕ КЛАНА
# ==========================
from database.models import async_session, Clan, ClanMember, User
from sqlalchemy import select

@klans_manage_router.message(F.text.lower().startswith("клан удалить"))
async def clan_delete(message: types.Message):

    clan = await get_clan_by_player(message.from_user.id)

    if not clan:
        return await message.answer("⚠️ Вы не в клане")

    if not await is_owner(message.from_user.id, clan):
        return await message.answer("⚠️ Только глава может удалить клан")

    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="✅ Подтвердить удаление",
                    callback_data=f"clan_delete_confirm_{clan.id}"
                )
            ],
            [
                InlineKeyboardButton(
                    text="❌ Отмена",
                    callback_data="clan_delete_cancel"
                )
            ]
        ]
    )

    await message.answer(
        "⚠️ Вы уверены, что хотите удалить клан?\nЭто действие необратимо!",
        reply_markup=keyboard
    )


@klans_manage_router.callback_query(F.data.startswith("clan_delete_"))
async def clan_delete_callback(call: types.CallbackQuery):

    # отмена
    if call.data == "clan_delete_cancel":
        await call.message.edit_text("❌ Удаление клана отменено")
        await call.answer()
        return

    clan_id = int(call.data.split("_")[-1])

    async with async_session() as session:

        clan = await session.get(Clan, clan_id)

        if not clan:
            await call.answer("⚠️ Клан не найден", show_alert=True)
            return

        # проверяем что кнопку нажал владелец
        if clan.owner_id != call.from_user.id:
            await call.answer("⚠️ Только глава может удалить клан", show_alert=True)
            return

        # получаем участников клана
        result = await session.execute(
            select(ClanMember).where(ClanMember.clan_id == clan_id)
        )
        members = result.scalars().all()

        for member in members:

            # находим пользователя
            result_user = await session.execute(
                select(User).where(User.user_id == member.user_id)
            )
            user = result_user.scalar_one_or_none()

            if user:
                user.clan_id = None

            await session.delete(member)

        # удаляем сам клан
        await session.delete(clan)

        await session.commit()

    await call.message.edit_text("✅ Клан успешно удалён")
    await call.answer()