# commands/yachts.py
from aiogram import Router, types
from utils.helpers import get_player, save_player
from utils.rating import update_user_rating
router = Router()

# нормализация текста (ё=е)
def norm(text: str):
    return text.lower().replace("ё", "е")

# ==========================
# СПИСОК ЯХТ
# ==========================
YACHTS_LIST = [
    {"name": "Маленькая моторка", "price": 10_000_000, "emoji": "🛥", "category": "Малые"},
    {"name": "Катер", "price": 20_000_000, "emoji": "🛥", "category": "Малые"},
    {"name": "Sunseeker 50", "price": 50_000_000, "emoji": "🛥", "category": "Средние"},
    {"name": "Azimut 55", "price": 100_000_000, "emoji": "🛥", "category": "Средние"},
    {"name": "Princess 60", "price": 200_000_000, "emoji": "🛥", "category": "Средние"},
    {"name": "Ferretti 70", "price": 400_000_000, "emoji": "🛥", "category": "Премиум"},
    {"name": "Sunseeker 100", "price": 700_000_000, "emoji": "🛥", "category": "Премиум"},
    {"name": "Mangusta 108", "price": 1_000_000_000, "emoji": "🛥", "category": "Премиум"},
    {"name": "Benetti 140", "price": 2_500_000_000, "emoji": "🛥", "category": "Супер-яхты"},
    {"name": "Lürssen 150", "price": 5_000_000_000, "emoji": "🛥", "category": "Супер-яхты"},
    {"name": "Oceanco 180", "price": 10_000_000_000, "emoji": "🛥", "category": "Супер-яхты"},
    {"name": "Feadship 200", "price": 20_000_000_000, "emoji": "🛥", "category": "Легендарные"},
    {"name": "Amels 210", "price": 40_000_000_000, "emoji": "🛥", "category": "Легендарные"},
    {"name": "Eclipse", "price": 70_000_000_000, "emoji": "🛥", "category": "Легендарные"},
    {"name": "History Supreme / Concept Yacht", "price": 150_000_000_000, "emoji": "🛥", "category": "Легендарные"},
]

# ==========================
# СПИСОК ЯХТ
# ==========================
@router.message(lambda m: m.text and norm(m.text) in ["яхты", "яхта", "клуб"])
async def yachts_list(message: types.Message):
    categories = ["Малые", "Средние", "Премиум", "Супер-яхты", "Легендарные"]
    text = "🛥 <b>YACHT CLUB MARINA</b> 🛥\nДобро пожаловать в яхт-клуб!\nВыберите яхту по вашему статусу 💸\n\n"
    for cat in categories:
        text += f"📌 <b>{cat}</b>\n"
        for idx, yacht in enumerate(YACHTS_LIST, start=1):
            if yacht["category"] == cat:
                text += f"{idx}. {yacht['emoji']} {yacht['name']} — {yacht['price']:,}$\n"
        text += "\n"
    text += "🛒 Команды:\nКупить яхту [номер]\nПродать яхту [номер]\n"
    await message.answer(text, parse_mode="HTML")

# ==========================
# ПОКУПКА ЯХТЫ
# ==========================
@router.message(lambda m: m.text and norm(m.text).startswith("купить яхту"))
async def buy_yacht(message: types.Message):
    user = message.from_user
    player = await get_player(user.id, user.first_name, f"@{user.username}" if user.username else None)

    try:
        number = int(norm(message.text).split()[-1])
    except:
        await message.answer("❌ Пример: Купить яхту [номер]")
        return

    if number <= 0 or number > len(YACHTS_LIST):
        await message.answer("❌ Неверный номер яхты.")
        return

    yacht = YACHTS_LIST[number - 1]
    if player.money < yacht["price"]:
        await message.answer("❌ У вас недостаточно денег для покупки этой яхты.")
        return

    player.money -= yacht["price"]
    props = player.property or []
    props.append({
        "type": "yacht",
        "name": yacht["name"],
        "price": yacht["price"],
        "emoji": yacht["emoji"]
    })
    player.property = props

    await save_player(player)
    # 🔹 обновляем рейтинг сразу
    await update_user_rating(player.user_id)
    await message.answer(f"✅ Вы успешно купили яхту {yacht['emoji']} {yacht['name']} за {yacht['price']:,}$!")

# ==========================
# ПРОДАЖА ЯХТЫ
# ==========================
@router.message(lambda m: m.text and norm(m.text).startswith("продать яхту"))
async def sell_yacht(message: types.Message):
    user = message.from_user
    player = await get_player(user.id, user.first_name, f"@{user.username}" if user.username else None)

    yachts = [p for p in player.property or [] if isinstance(p, dict) and p.get("type") == "yacht"]
    if not yachts:
        await message.answer("❌ У вас нет яхт.")
        return

    try:
        number = int(norm(message.text).split()[-1])
    except:
        await message.answer("❌ Пример: Продать яхту [номер]")
        return

    if number <= 0 or number > len(yachts):
        await message.answer("❌ Неверный номер яхты.")
        return

    yacht = yachts[number - 1]
    refund = int(yacht["price"] * 0.79)
    player.money += refund
    player.property.remove(yacht)

    await save_player(player)
    # 🔹 обновляем рейтинг сразу
    await update_user_rating(player.user_id)
    await message.answer(f"💰 Вы продали яхту {yacht['emoji']} {yacht['name']} и получили {refund:,}$ назад.")