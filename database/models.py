import os
from sqlalchemy import Column, Integer, BigInteger, String, Float, TIMESTAMP, JSON, func, select
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import declarative_base, sessionmaker
from sqlalchemy.ext.mutable import MutableDict, MutableList
from datetime import datetime

# ==================================================
# URL БАЗЫ
# ==================================================

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql+asyncpg://postgres:XttjikfnGlZfKbclZgzNXTuXjsKsPQSi@trolley.proxy.rlwy.net:44061/railway"
)

# ==================================================
# ДВИЖОК
# ==================================================

engine = create_async_engine(
    DATABASE_URL,
    echo=False,
    pool_pre_ping=True,
    pool_size=10,
    max_overflow=20
)

# ==================================================
# СЕССИЯ
# ==================================================

async_session = sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False
)

# ==================================================
# BASE
# ==================================================

Base = declarative_base()
class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(BigInteger, unique=True, nullable=False, index=True)

    nickname = Column(String, nullable=True)
    last_nick_change = Column(TIMESTAMP, nullable=True)

    username = Column(String, nullable=True)
    tg_username = Column(String, nullable=True)

    money = Column(BigInteger, default=0)
    bank = Column(BigInteger, default=0)
    deposit = Column(BigInteger, default=0)

    last_deposit_put = Column(TIMESTAMP, nullable=True)
    last_deposit_take = Column(TIMESTAMP, nullable=True)

    btc = Column(Float, default=0.0)

    energy = Column(Integer, default=100)
    last_energy_tick = Column(Float, default=lambda: datetime.utcnow().timestamp())

    rating = Column(BigInteger, default=0)
    exp = Column(BigInteger, default=0)
    games_played = Column(BigInteger, default=0)
    status = Column(String, default="Обычный")
    clan_id = Column(Integer, nullable=True)

    # JSON
    property = Column(MutableList.as_mutable(JSON), default=lambda: [])
    business = Column(MutableDict.as_mutable(JSON), default=lambda: {})
    inventory = Column(MutableDict.as_mutable(JSON), default=lambda: {})

    biz_account = Column(BigInteger, default=0)

    # Игры
    last_mine = Column(Float, default=0.0)
    last_bonus_time = Column(TIMESTAMP, nullable=True)
    last_heist = Column(TIMESTAMP, nullable=True)
    jail_until = Column(TIMESTAMP, nullable=True)

    # Охота
    ammo = Column(Integer, default=0)
    boosts = Column(MutableDict.as_mutable(JSON), default=lambda: {})
    loot = Column(MutableDict.as_mutable(JSON), default=lambda: {})
    kills = Column(Integer, default=0)

    registration_date = Column(TIMESTAMP, server_default=func.now())
    last_active = Column(TIMESTAMP, server_default=func.now())

    # Брак
    married = Column(BigInteger, nullable=True)

    # Лимиты переводов
    limit_sent = Column(BigInteger, default=0)
    limit_reset = Column(String, default="")
    tax_debt = Column(BigInteger, default=0)  # долг по налогам
    last_tax = Column(TIMESTAMP, nullable=True)  # когда начисляли налог
    # ==============================
    # Спортзал
    # ==============================
    strength = Column(Integer, default=1)       # сила
    last_gym = Column(TIMESTAMP, nullable=True) # время последнего спортзала
    exp = Column(BigInteger, default=0)
# ==================================================
# МОДЕЛЬ ДОНАТА
# ==================================================
class Donation(Base):
    __tablename__ = "donations"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(BigInteger, nullable=False, index=True)  # ссылка на пользователя
    amount = Column(BigInteger, default=0)  # сумма доната
    currency = Column(String, default="$")  # валюта, например "$", "₽", "₴"
    method = Column(String, nullable=True)  # способ оплаты (qiwi, card, crypto и т.д.)
    status = Column(String, default="pending")  # статус: pending, completed, failed

    created_at = Column(TIMESTAMP, server_default=func.now())
    updated_at = Column(TIMESTAMP, server_default=func.now(), onupdate=func.now())
# ==================================================
# МОДЕЛЬ КЛАНА
# ==================================================
class Clan(Base):
    __tablename__ = "clans"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    name = Column(String, nullable=False, unique=True)
    owner_id = Column(BigInteger, nullable=False)

    type = Column(String, default="открытый")

    rating = Column(BigInteger, default=0)
    exp = Column(BigInteger, default=0)
    money = Column(BigInteger, default=0)

    wins = Column(Integer, default=0)
    losses = Column(Integer, default=0)

    attacks_made = Column(Integer, default=0)
    attacked_by = Column(BigInteger, default=0)

    # 🔹 НАСТРОЙКИ КЛАНА
    settings = Column(
        MutableDict.as_mutable(JSON),
        default=lambda: {
            "invite": 4,
            "kick": 4,
            "ranks": 4,
            "withdraw": 4,
            "rob": 4,
            "war": 4,
            "rename": 4
        }
    )

    created_at = Column(TIMESTAMP, server_default=func.now())


# ==================================================
# МОДЕЛЬ ЧЛЕНОВ КЛАНА
# ==================================================
class ClanMember(Base):
    __tablename__ = "clan_members"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    clan_id = Column(BigInteger, nullable=False, index=True)
    user_id = Column(BigInteger, nullable=False, index=True)

    rank = Column(Integer, default=1)
    # 1-Малый, 2-Младший, 3-Старший, 4-Заместитель, 5-Глава

    battle_member = Column(Integer, default=0)
    # 0 - нет, 1 - в боевом составе

    joined_at = Column(TIMESTAMP, server_default=func.now())


# ==================================================
# МОДЕЛЬ КЛАНОВЫХ ВОЙН
# ==================================================
class ClanWar(Base):
    __tablename__ = "clan_wars"

    id = Column(BigInteger, primary_key=True, autoincrement=True)

    attacker_id = Column(BigInteger, nullable=False)
    defender_id = Column(BigInteger, nullable=False)

    money_stake = Column(BigInteger, default=0)
    rep_stake = Column(BigInteger, default=0)

    status = Column(String, default="pending")
    # pending / accepted / refused / ended

    created_at = Column(TIMESTAMP, server_default=func.now())

    last_update = Column(
        TIMESTAMP,
        server_default=func.now(),
        onupdate=func.now()
    )
# ==================================================
# МОДЕЛЬ ДУЭЛИ
# ==================================================

class Duel(Base):
    __tablename__ = "duels"

    id = Column(Integer, primary_key=True, autoincrement=True)

    p1 = Column(BigInteger, nullable=False)
    p2 = Column(BigInteger, nullable=True)

    hp1 = Column(Integer, default=100)
    hp2 = Column(Integer, default=100)

    turn = Column(BigInteger, nullable=True)

    status = Column(String, default="wait")
    # wait / fight / end

    chat_id = Column(BigInteger)
    message_id = Column(BigInteger)

    last_turn_time = Column(Float, default=lambda: datetime.utcnow().timestamp())

    created_at = Column(TIMESTAMP, server_default=func.now())


# ==================================================
# МОДЕЛЬ БИЗНЕСА
# ==================================================

class Business(Base):
    __tablename__ = "businesses"

    id = Column(Integer, primary_key=True, autoincrement=True)
    owner_id = Column(BigInteger, nullable=False, index=True)  # user_id из таблицы User
    type = Column(String, nullable=False)  # shop, vape, store, security, nightclub, strip, car, yacht, casino, bank, lab, spaceport, build, it, quantum, narc

    level = Column(Integer, default=0)
    status = Column(String, default="closed")  # closed / working
    cycle = Column(Integer, default=3600)
    last_cycle = Column(Float, default=lambda: datetime.utcnow().timestamp())

    income = Column(BigInteger, default=0)
    items = Column(Integer, default=0)
    max_items = Column(Integer, default=0)
    total_earned = Column(BigInteger, default=0)
    upgrades = Column(Integer, default=0)

    created_at = Column(TIMESTAMP, server_default=func.now())


# ==================================================
# ИНИЦИАЛИЗАЦИЯ БД
# ==================================================

async def init_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    print("✅ Таблицы созданы")


# ==================================================
# ПОЛУЧИТЬ ИЛИ СОЗДАТЬ ПОЛЬЗОВАТЕЛЯ
# ==================================================

async def get_or_create_user(user_id: int, nickname=None, tg_username=None):
    async with async_session() as session:
        async with session.begin():
            result = await session.execute(
                select(User).where(User.user_id == user_id)
            )
            user = result.scalar_one_or_none()
            if user is None:
                user = User(
                    user_id=user_id,
                    nickname=nickname,
                    tg_username=tg_username
                )
                session.add(user)
                await session.flush()
            return user


# ==================================================
# ОБНОВЛЕНИЕ АКТИВНОСТИ
# ==================================================

async def update_user_activity(user_id: int, energy_delta: int = 0):
    async with async_session() as session:
        async with session.begin():
            result = await session.execute(
                select(User).where(User.user_id == user_id)
            )
            user = result.scalar_one_or_none()
            if not user:
                return None
            user.energy = max(0, min(100, user.energy + energy_delta))
            user.last_energy_tick = datetime.utcnow().timestamp()
            user.last_active = datetime.utcnow()
            return user


# ==================================================
# ПРИМЕР ЗАПУСКА
# ==================================================

if __name__ == "__main__":
    import asyncio

    async def main():
        await init_db()

        user = await get_or_create_user(
            5936083259,
            nickname="Artem",
            tg_username="artem_bot"
        )
        print(f"Пользователь: {user.user_id}")

        user = await update_user_activity(user.user_id, -5)
        print(f"Энергия: {user.energy}")

    asyncio.run(main())
