# commands/klans/klans_commands.py
from aiogram import Router, types, F
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
import logging
from datetime import datetime
from sqlalchemy import select
from database.models import async_session, User, Clan, ClanMember
from utils.helpers import get_mention

CLAN_PRICE = 50_000_000  # цена покупки клана

logger = logging.getLogger("clan_logger")
logger.setLevel(logging.INFO)
formatter = logging.Formatter("%(asctime)s | %(levelname)s | %(message)s")
file_handler = logging.FileHandler("logs/klans.log", encoding="utf-8")
file_handler.setFormatter(formatter)
if logger.hasHandlers():
    logger.handlers.clear()
logger.addHandler(file_handler)

klans_router = Router()

# ==============================
# Кнопки
# ==============================
def clan_main_kb(clan_id, owner_id):
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="🔧 Настройки", callback_data=f"clan_settings_{owner_id}_{clan_id}"),
            InlineKeyboardButton(text="👥 Участники", callback_data=f"clan_members_{clan_id}")
        ],
        [
            InlineKeyboardButton(text="👑 Рейтинг Кланов", callback_data="clan_rating")
        ]
    ])

def clan_back_kb(clan_id, owner_id):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="⬅ Назад", callback_data=f"clan_back_{owner_id}_{clan_id}")]
    ])

# ==============================
# Проверка участия
# ==============================
async def protect_member(user_id: int, clan_id: int):
    async with async_session() as session:
        result = await session.execute(select(ClanMember).where(
            ClanMember.user_id == user_id,
            ClanMember.clan_id == clan_id
        ))
        member = result.scalar_one_or_none()
        return member is not None

# ==============================
# Создание клана
# ==============================
@klans_router.message(F.text.casefold().startswith("создать клан"))
async def create_clan_cmd(message: types.Message):
    user_id = message.from_user.id
    args = message.text.split(maxsplit=2)
    if len(args) < 3:
        await message.answer("⚠️ Использование: создать клан НазваниеКлана")
        return

    clan_name = args[2].strip()

    async with async_session() as session:
        # Получаем пользователя
        result = await session.execute(select(User).where(User.user_id == user_id))
        user = result.scalar_one_or_none()
        if not user:
            await message.answer("⚠️ Пользователь не найден в базе")
            return

        # Проверяем, есть ли уже клан
        if user.clan_id:
            await message.answer("⚠️ Вы уже состоите в клане")
            return

        # Проверяем деньги
        if user.money < CLAN_PRICE:
            await message.answer(f"⚠️ Недостаточно денег для создания клана ({CLAN_PRICE})")
            return

        # Проверяем уникальность названия
        result = await session.execute(select(Clan).where(Clan.name.ilike(clan_name)))
        exists = result.scalar_one_or_none()
        if exists:
            await message.answer("⚠️ Клан с таким названием уже существует!")
            return

        # Создаем клан
        new_clan = Clan(
            name=clan_name,
            owner_id=user_id,
            type="открытый",
            rating=1000,
            exp=0,
            money=0,
            wins=0,
            losses=0,
            attacked_by=0,
            created_at=datetime.utcnow()
        )
        session.add(new_clan)
        await session.flush()  # чтобы получить ID клана

        # Создаем запись участника (глава)
        clan_member = ClanMember(
            clan_id=new_clan.id,
            user_id=user_id,
            rank=5,
            battle_member=1,
            joined_at=datetime.utcnow()
        )
        session.add(clan_member)

        # Списываем деньги
        user.money -= CLAN_PRICE
        user.clan_id = new_clan.id

        await session.commit()

    await message.answer(f"✅ Клан '{clan_name}' успешно создан")

# ==================================================
# КОМАНДА "МОЙ КЛАН"
# ==================================================
@klans_router.message(F.text.casefold() == "мой клан")
async def my_clan_cmd(message: types.Message):
    user_id = message.from_user.id

    # Получаем пользователя из базы
    async with async_session() as session:
        async with session.begin():
            result = await session.execute(select(User).where(User.user_id == user_id))
            player = result.scalar_one_or_none()
            if not player:
                await message.answer("⚠️ Пользователь не найден")
                return

    # Проверяем есть ли клан
    if not player.clan_id:
        await message.answer("⚠️ Вы не состоите в клане")
        return

    # Получаем клан
    async with async_session() as session:
        async with session.begin():
            result = await session.execute(select(Clan).where(Clan.id == player.clan_id))
            clan = result.scalar_one_or_none()
            if not clan:
                await message.answer("⚠️ Клан не найден")
                return

    # Список участников клана
    async with async_session() as session:
        async with session.begin():
            result = await session.execute(select(User).where(User.clan_id == clan.id))
            members = result.scalars().all()

    # Считаем силу клана (exp всех участников)
    total_exp = sum(m.exp for m in members)

    # Получаем упоминание главы клана
    owner_mention = await get_mention(clan.owner_id)

    # Формируем текст
    text = (
        f"🏰 Информация о Вашем клане:\n"
        f"━━━━━━━━━━━━━━━━━\n"
        f"✏️ Название: {clan.name}\n"
        f"━━━━━━━━━━━━━━━━━\n"
        f"🏰 ID клана: <code>{clan.id}</code>\n"
        f"🔓 Тип клана: {clan.type}\n"
        f"👤 Глава: {owner_mention}\n"
        f"👥 Участников: {len(members)}\n"
        f"👑 Рейтинг Клана: {clan.rating}\n"
        f"💪 Сила Клана: {total_exp}\n"
        f"💰 В казне клана: {clan.money}\n"
        f"🔥 Побед: {clan.wins}, поражений: {clan.losses}\n"
        f"🗡 На вас нападало: {clan.attacked_by} кланов"
    )

    await message.answer(text, reply_markup=clan_main_kb(clan.id, clan.owner_id))

# ==================================================
# CALLBACK: ПРОСМОТР УЧАСТНИКОВ КЛАНА
# ==================================================
@klans_router.callback_query(F.data.startswith("clan_members_"))
async def clan_members_cb(call: types.CallbackQuery):
    clan_id = int(call.data.split("_")[-1])

    # Получаем клан
    async with async_session() as session:
        async with session.begin():
            result = await session.execute(select(Clan).where(Clan.id == clan_id))
            clan = result.scalar_one_or_none()
            if not clan:
                await call.answer("⚠️ Клан не найден", show_alert=True)
                return

    # Получаем участников
    async with async_session() as session:
        async with session.begin():
            result = await session.execute(select(User).where(User.clan_id == clan.id))
            members = result.scalars().all()

    # Ранги участников
    rank_map = {1: "Малый", 2: "Младший", 3: "Старший", 4: "Заместитель", 5: "Глава"}

    players = []
    for m in members:
        # Если у тебя есть отдельная таблица ClanMember с рангами
        async with async_session() as session:
            async with session.begin():
                result = await session.execute(select(ClanMember).where(
                    ClanMember.user_id == m.user_id, ClanMember.clan_id == clan.id
                ))
                cm = result.scalar_one_or_none()
                rank = cm.rank if cm else 1

        players.append({
            "id": m.user_id,
            "mention": await get_mention(m.user_id),
            "rank": rank,
            "rank_name": rank_map.get(rank, "Неизвестно")
        })

    players.sort(key=lambda x: x["rank"], reverse=True)

    text = f"👥 Участники клана '{clan.name}'\n━━━━━━━━━━━━━━━━━━━\n📊 Всего участников: {len(members)}\n━━━━━━━━━━━━━━━━━━━\n\n"
    for i, p in enumerate(players, 1):
        text += (
            f"{i}. {p['mention']}\n"
            f"🎖 Ранг: {p['rank_name']}\n"
            f"🆔 ID: <code>{p['id']}</code>\n"
            f"───────────────────\n"
        )

    await call.message.edit_text(text, reply_markup=clan_back_kb(clan.id, clan.owner_id))
    await call.answer()

# ==================================================
# CALLBACK: НАСТРОЙКИ КЛАНА
# ==================================================
@klans_router.callback_query(F.data.startswith("clan_settings_"))
async def clan_settings_cb(call: types.CallbackQuery):
    from database.models import async_session, Clan, ClanMember
    from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
    from sqlalchemy import select

    parts = call.data.split("_")
    clan_id = int(parts[-1])

    async with async_session() as session:
        # Получаем клан
        result = await session.execute(select(Clan).where(Clan.id == clan_id))
        clan = result.scalar_one_or_none()
        if not clan:
            await call.answer("⚠️ Клан не найден", show_alert=True)
            return

        # Инициализация настроек по умолчанию, если их нет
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
            session.add(clan)
            await session.commit()

        # Проверка участия пользователя
        result = await session.execute(
            select(ClanMember).where(
                ClanMember.user_id == call.from_user.id,
                ClanMember.clan_id == clan.id
            )
        )
        member = result.scalar_one_or_none()
        if not member:
            await call.answer("⚠️ Вы не состоите в клане", show_alert=True)
            return

        # Формируем текст с актуальными уровнями и типом клана
        s = clan.settings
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

        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="⬅ Назад", callback_data=f"clan_back_{clan.owner_id}_{clan.id}")]
        ])

        await call.message.edit_text(text, reply_markup=keyboard)
        await call.answer()
# ==================================================
# CALLBACK: УДАЛЕНИЕ КЛАНА
# ==================================================
@klans_router.callback_query(F.data.startswith("delete_clan_"))
async def delete_clan_cb(call: types.CallbackQuery):
    parts = call.data.split("_")
    clan_id = int(parts[-1])
    user_id = call.from_user.id

    async with async_session() as session:
        async with session.begin():
            result = await session.execute(select(Clan).where(Clan.id == clan_id))
            clan = result.scalar_one_or_none()
            if not clan:
                await call.answer("⚠️ Клан не найден", show_alert=True)
                return
            if clan.owner_id != user_id:
                await call.answer("⛓ Это не ваш клан", show_alert=True)
                return

    # Кнопки подтверждения
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✅ Подтвердить удаление", callback_data=f"confirm_delete_{user_id}_{clan_id}")],
        [InlineKeyboardButton(text="⬅ Назад", callback_data=f"clan_back_{user_id}_{clan_id}")]
    ])

    await call.message.edit_text("⚠ Вы уверены, что хотите удалить клан?", reply_markup=keyboard)
    await call.answer()


@klans_router.callback_query(F.data.startswith("confirm_delete_"))
async def confirm_delete_cb(call: types.CallbackQuery):
    parts = call.data.split("_")
    clan_id = int(parts[-1])
    user_id = int(parts[-2])

    async with async_session() as session:
        async with session.begin():
            # Получаем клан
            result = await session.execute(select(Clan).where(Clan.id == clan_id))
            clan = result.scalar_one_or_none()
            if not clan:
                await call.answer("⚠️ Клан не найден", show_alert=True)
                return

            # Получаем всех участников клана
            result = await session.execute(select(User).where(User.clan_id == clan.id))
            members = result.scalars().all()

            # Снимаем клан с участников
            for m in members:
                m.clan_id = None
                await session.flush()

            # Удаляем клан
            await session.delete(clan)
            await session.flush()

    await call.message.edit_text("✅ Клан успешно удалён")
    await call.answer()


# ==================================================
# CALLBACK: РЕЙТИНГ КЛАНОВ
# ==================================================
@klans_router.callback_query(F.data == "clan_rating")
async def clan_rating_cb(call: types.CallbackQuery):
    async with async_session() as session:
        async with session.begin():
            result = await session.execute(select(Clan).order_by(Clan.rating.desc()).limit(10))
            top_clans = result.scalars().all()

    lines = ["🏆 ТОП 10 КЛАНОВ", "━━━━━━━━━━━━━━━━━━━"]
    if not top_clans:
        lines.append("⚠️ Кланов пока нет")
    else:
        medals = ["🥇", "🥈", "🥉"]
        for i, c in enumerate(top_clans, 1):
            medal = medals[i - 1] if i <= 3 else "⭐"
            async with async_session() as session:
                # Количество участников
                result = await session.execute(select(User).where(User.clan_id == c.id))
                members_count = len(result.scalars().all())

            lines.append(
                f"{medal} {i}. {c.name}\n"
                f"📊 Рейтинг: {c.rating}\n"
                f"👥 Участников: {members_count}\n"
                f"───────────────────"
            )

    text = "\n".join(lines)

    # Получаем игрока, чтобы вернуть кнопку назад
    user_id = call.from_user.id
    async with async_session() as session:
        async with session.begin():
            result = await session.execute(select(User).where(User.user_id == user_id))
            player = result.scalar_one_or_none()
            cid = player.clan_id if player else 0

            result = await session.execute(select(Clan).where(Clan.id == cid))
            clan = result.scalar_one_or_none()
            owner_id = clan.owner_id if clan else 0

    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="⬅ Назад", callback_data=f"clan_back_{owner_id}_{cid}")]
    ])

    await call.message.edit_text(text, reply_markup=keyboard)
    await call.answer()

# ==================================================
# CALLBACK: КНОПКА "НАЗАД"
# ==================================================
@klans_router.callback_query(F.data.startswith("clan_back_"))
async def clan_back_cb(call: types.CallbackQuery):
    parts = call.data.split("_")
    if len(parts) < 3:
        await call.answer("⚠ Ошибка данных", show_alert=True)
        return

    owner_id = int(parts[2])
    clan_id = int(parts[3]) if len(parts) > 3 else 0

    async with async_session() as session:
        async with session.begin():
            result = await session.execute(select(Clan).where(Clan.id == clan_id))
            clan = result.scalar_one_or_none()
            if not clan:
                await call.answer("⚠️ Клан не найден", show_alert=True)
                return

            # Список участников клана
            result = await session.execute(select(User).where(User.clan_id == clan.id))
            members = result.scalars().all()

    # Считаем силу клана
    total_exp = sum(m.exp for m in members)

    # Получаем упоминание главы клана
    owner_mention = await get_mention(clan.owner_id)

    # Формируем текст для главного меню клана
    text = (
        f"🏰 Информация о Вашем клане:\n"
        f"━━━━━━━━━━━━━━━━━\n"
        f"✏️ Название: {clan.name}\n"
        f"━━━━━━━━━━━━━━━━━\n"
        f"🏰 ID клана: <code>{clan.id}</code>\n"
        f"🔓 Тип клана: {clan.type}\n"
        f"👤 Глава: {owner_mention}\n"
        f"👥 Участников: {len(members)}\n"
        f"👑 Рейтинг Клана: {clan.rating}\n"
        f"💪 Сила Клана: {total_exp}\n"
        f"💰 В казне клана: {clan.money}\n"
        f"🔥 Побед: {clan.wins}, поражений: {clan.losses}\n"
        f"🗡 На вас нападало: {clan.attacked_by} кланов"
    )

    await call.message.edit_text(text, reply_markup=clan_main_kb(clan.id, clan.owner_id))
    await call.answer()