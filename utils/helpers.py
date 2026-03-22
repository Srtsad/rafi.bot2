import time
import random
import logging
from datetime import datetime, timedelta
import requests
from sqlalchemy.future import select
from database.db import async_session
from database.models import User

# ⚡ Энергия
ENERGY_MAX = 100
ENERGY_TICK = 5
ENERGY_INTERVAL = 600  # 10 минут

# ⚡ Удаление неактивных (4 месяца)
INACTIVE_DAYS = 120

# 💰 Стартовый баланс для нового игрока
START_BALANCE = 670_000

logger = logging.getLogger("game_logger")

# ======================
# Удаление неактивных игроков
# ======================
async def remove_inactive_players():
    async with async_session() as session:
        now = datetime.utcnow()
        result = await session.execute(
            select(User).where(User.last_active <= now - timedelta(days=INACTIVE_DAYS))
        )
        removed = result.scalars().all()
        count = len(removed)
        for user in removed:
            await session.delete(user)
        await session.commit()
        if count:
            logger.info(f"Удалено {count} неактивных пользователей")

# ======================
# Получение игрока
# ======================
async def get_player(user_id: int, username: str = None, tg_username: str = None):
    await remove_inactive_players()
    async with async_session() as session:
        result = await session.execute(select(User).where(User.user_id == user_id))
        player = result.scalar_one_or_none()
        created = False
        now = datetime.utcnow()

        if not player:
            created = True
            player = User(
                user_id=user_id,
                username=username or f"Игрок {user_id}",
                tg_username=tg_username or "",
                energy=ENERGY_MAX,
                last_energy_tick=time.time(),
                registration_date=now,
                last_active=now,
                money=START_BALANCE  # стартовый баланс
            )
            session.add(player)
            await session.commit()
            await session.refresh(player)
        else:
            if username:
                player.username = username
            if tg_username:
                player.tg_username = tg_username
            player.last_active = now
            _update_energy(player)
            await session.commit()
            await session.refresh(player)

        if created:
            logger.info(f"Новый игрок зарегистрирован: {user_id} | стартовый баланс: {START_BALANCE}")
        else:
            logger.info(f"Активность пользователя: {user_id}")

        return player

# ======================
# Экспорт get_or_create_user для ларька и других команд
# ======================
get_or_create_user = get_player

# ======================
# Сохранение игрока
# ======================
async def save_player(player: User):
    async with async_session() as session:
        session.add(player)
        await session.commit()
        await session.refresh(player)

# ======================
# Обновление энергии
# ======================
def _update_energy(player: User):
    now = time.time()
    last_tick = player.last_energy_tick or now
    elapsed = now - last_tick
    ticks = int(elapsed // ENERGY_INTERVAL)
    if ticks > 0:
        player.energy = min(ENERGY_MAX, (player.energy or 0) + ticks * ENERGY_TICK)
        player.last_energy_tick = last_tick + ticks * ENERGY_INTERVAL

# ======================
# Смена ника
# ======================
async def change_nick(user_id: int, new_nick: str):
    player = await get_player(user_id)
    now = datetime.utcnow()
    if player.last_nick_change and now - player.last_nick_change < timedelta(days=1):
        return False, "⏳ Ник можно менять раз в сутки"
    player.nickname = new_nick
    player.last_nick_change = now
    await save_player(player)
    logger.info(f"Смена ника: {user_id} -> {new_nick}")
    return True, None

# ======================
# Упоминание игрока
# ======================
async def get_mention(user_id: int, username: str = None):
    player = await get_player(user_id, username)
    name = player.nickname or player.username or f"Игрок"
    return f'<a href="tg://user?id={user_id}">{name}</a>'

# ======================
# Получение всех игроков
# ======================
async def get_all_players():
    async with async_session() as session:
        result = await session.execute(select(User))
        return result.scalars().all()

# ======================
# Баланс BTC
# ======================
async def get_btc_balance(user_id: int):
    player = await get_player(user_id)
    return player.btc or 0.0

async def change_btc_balance(user_id: int, amount: float):
    player = await get_player(user_id)
    player.btc = round((player.btc or 0.0) + amount, 8)
    await save_player(player)
    logger.info(f"BTC изменение: {user_id} | {amount}")

# ======================
# Получение цены BTC
# ======================
def get_btc_price():
    try:
        r = requests.get(
            "https://api.coingecko.com/api/v3/simple/price",
            params={"ids": "bitcoin", "vs_currencies": "usd"},
            timeout=10
        )
        return r.json()["bitcoin"]["usd"]
    except Exception as e:
        logger.error(f"Ошибка получения BTC: {e}")
        return None

# ======================
# Ограбление
# ======================
async def try_heist(user_id: int):
    player = await get_player(user_id)
    now = datetime.utcnow()
    if player.last_heist and now - player.last_heist < timedelta(days=1):
        return "cooldown", 0
    success = random.randint(1, 100) <= 45
    reward = 0
    if success:
        reward = random.randint(5_000_000, 15_000_000)
        player.money = (player.money or 0) + reward
    player.last_heist = now
    await save_player(player)
    logger.info(f"Ограбление: {user_id} | success={success} | reward={reward}")
    return "success" if success else "fail", reward

# ======================
# Хелперы
# ======================
def can_do_once_per_day(last_time):
    if not last_time:
        return True
    return datetime.utcnow() - last_time >= timedelta(days=1)

async def update_usernames(user_id, username=None, tg_username=None):
    player = await get_player(user_id)
    if username:
        player.username = username
    if tg_username:
        player.tg_username = tg_username
    await save_player(player)

async def register_or_update_player_interaction(user_id, username=None, tg_username=None):
    return await get_player(user_id, username=username, tg_username=tg_username)

# ==========================
# КЛАНЫ
# ==========================
from database.models import async_session, Clan, User
from sqlalchemy import select

async def get_clan_by_player(user_id: int):
    """
    Возвращает объект Clan, к которому принадлежит игрок.
    """
    async with async_session() as session:
        # Получаем игрока
        result = await session.execute(select(User).where(User.user_id == user_id))
        player = result.scalar_one_or_none()
        if not player or not player.clan_id:
            return None

        # Получаем клан
        result = await session.execute(select(Clan).where(Clan.id == player.clan_id))
        clan = result.scalar_one_or_none()
        return clan


async def is_owner(user_id: int, clan):
    """
    Проверяет, является ли игрок владельцем клана.
    """
    return clan and clan.owner_id == user_id

# ==========================
# КЛАНЫ: Репутация
# ==========================
from database.models import async_session, Clan, ClanMember
from sqlalchemy import select
from datetime import datetime
import logging

CLAN_START_REPUTATION = 1_000  # стартовая репутация нового клана

logger = logging.getLogger("clan_logger")

# =====================================
# При создании нового клана
# =====================================
async def give_starting_reputation(clan_id: int):
    async with async_session() as session:
        clan = await session.get(Clan, clan_id)
        if clan:
            clan.rating = CLAN_START_REPUTATION
            await session.commit()
            logger.info(f"Клан {clan.name} ({clan_id}) получил стартовую репутацию {CLAN_START_REPUTATION}")

# =====================================
# Ежедневное начисление репутации
# =====================================
async def daily_clan_reputation():
    """
    Ежедневно добавляет к рейтингу клана количество участников.
    """
    async with async_session() as session:
        # Получаем все кланы
        result = await session.execute(select(Clan))
        clans = result.scalars().all()

        for clan in clans:
            # Считаем количество участников
            result = await session.execute(select(ClanMember).where(ClanMember.clan_id == clan.id))
            members = result.scalars().all()
            count_members = len(members)

            if count_members > 0:
                clan.rating += count_members
                await session.commit()
                logger.info(f"Клан {clan.name} ({clan.id}) получил {count_members} репутации (всего: {clan.rating})")