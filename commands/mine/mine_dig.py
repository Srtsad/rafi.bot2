from aiogram import Router, types
from sqlalchemy.ext.mutable import MutableDict
from utils.helpers import get_player, save_player, get_mention
import random
import time

router = Router()

ENERGY_COST = 10
COOLDOWN = 5

RESOURCES = [
    {"name": "железо", "chance": 40, "text": "🪨 Обычная находка\n⛓ Железо ×1\n📦 Добавлено\n⚡ −10 энергии"},
    {"name": "золото", "chance": 10, "text": "🪨 Обычная находка\n🌕 Золото ×1\n📦 Добавлено\n⚡ −10 энергии"},
    {"name": "никель", "chance": 6, "text": "🛠 Промышленная жила\n🪙 Никель ×1\n📦 Добавлено\n⚡ −10 энергии"},
    {"name": "астролит", "chance": 3, "text": "🛠 Промышленная жила\n🛰 Астролит ×1\n📦 Добавлено\n⚡ −10 энергии"},
    {"name": "алмаз", "chance": 5, "text": "💎 Редкая жила\n💎 Алмаз ×1\n📦 Добавлено\n⚡ −10 энергии"},
]

def can_mine(player):
    energy = player.energy or 0
    last_mine = getattr(player, "last_mine", 0) or 0
    now = time.time()
    if energy < ENERGY_COST:
        return False, "no_energy"
    if now - last_mine < COOLDOWN:
        return False, "cooldown"
    return True, None

def mine_once():
    roll = random.uniform(0, 100)
    cumulative = 0
    for res in RESOURCES:
        cumulative += res["chance"]
        if roll <= cumulative:
            return res["name"], res["text"]
    return None, "🌫 Пустая порода\n📦 Ничего не найдено\n⚡ −10 энергии"

@router.message(lambda m: m.text and m.text.lower() == "копать руду")
async def cmd_mine(message: types.Message):
    user_id = message.from_user.id
    player = await get_player(user_id)
    mention = await get_mention(user_id, message.from_user.first_name)  # ⚡ await

    # Инициализация инвентаря
    if not getattr(player, "inventory", None):
        player.inventory = MutableDict({"ores": {}, "items": []})
    else:
        if not isinstance(player.inventory, MutableDict):
            player.inventory = MutableDict(player.inventory)
        player.inventory.setdefault("ores", {})
        player.inventory.setdefault("items", [])

    ok, reason = can_mine(player)
    if not ok:
        if reason == "no_energy":
            await message.answer(f"❌ Недостаточно энергии ({ENERGY_COST} нужно)")
        elif reason == "cooldown":
            await message.answer("⏳ Подожди, ты только что копал!")
        return

    ore, text = mine_once()
    if ore:
        ores = player.inventory["ores"]
        ores[ore] = ores.get(ore, 0) + 1

    player.energy -= ENERGY_COST
    player.last_mine = time.time()

    await save_player(player)
    await message.answer(text)