from database.db import async_session
from database.models import User

# ⚒️ Цены на руду
ORE_PRICES = {
    "железо": 120_000,
    "золото": 450_000,
    "алмаз": 2_500_000,
    "аметист": 4_000_000,
    "аквамарин": 6_500_000,
    "изумруд": 9_000_000,
    "кварциум": 15_000_000,
    "материя": 22_000_000,
    "плазма": 35_000_000,
    "нейронит": 50_000_000,
    "никель": 75_000_000,
    "астролит": 120_000_000,
    "титан": 200_000_000,
    "кобальт": 300_000_000,
    "энергон": 450_000_000,
    "эктоплазма": 600_000_000,
    "хрононий": 800_000_000,
    "генезиум": 1_000_000_000,
    "палладий": 1_500_000_000
}


# ===== Получить руду игрока =====
async def get_ores(user_id: int) -> dict:
    async with async_session() as session:
        user = await session.get(User, user_id)
        if not user:
            return {}
        inventory = user.inventory or {}
        ores = inventory.get("ores", {})
        return ores


# ===== Добавить руду =====
async def add_ore(user_id: int, ore: str, amount: int):
    async with async_session() as session:
        user = await session.get(User, user_id)
        if not user:
            return

        inventory = user.inventory or {"ores": {}, "items": []}
        ores = inventory.get("ores", {})

        ores[ore] = ores.get(ore, 0) + amount
        inventory["ores"] = ores
        user.inventory = inventory

        await session.commit()
        await session.refresh(user)


# ===== Убрать руду =====
async def remove_ore(user_id: int, ore: str, amount: int) -> bool:
    async with async_session() as session:
        user = await session.get(User, user_id)
        if not user:
            return False

        inventory = user.inventory or {}
        ores = inventory.get("ores", {})

        if ores.get(ore, 0) < amount:
            return False

        ores[ore] -= amount
        if ores[ore] <= 0:
            del ores[ore]

        inventory["ores"] = ores
        user.inventory = inventory

        await session.commit()
        await session.refresh(user)
        return True