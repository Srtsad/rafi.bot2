# commands/phones.py
from aiogram import Router, types
from utils.helpers import get_player, save_player
from utils.rating import update_user_rating
router = Router()

# нормализация текста (ё=е)
def norm(text: str):
    return text.lower().replace("ё", "е")

# ==========================
# СПИСОК ТЕЛЕФОНОВ
# ==========================
PHONES = [
    {"name": "Nokia 3310", "price": 10_000},
    {"name": "Samsung A01", "price": 50_000},
    {"name": "Redmi 9A", "price": 100_000},
    {"name": "iPhone SE", "price": 200_000},
    {"name": "Samsung A12", "price": 400_000},
    {"name": "Redmi Note 12", "price": 700_000},
    {"name": "iPhone 12", "price": 1_000_000},
    {"name": "Galaxy S21", "price": 2_000_000},
    {"name": "iPhone 13", "price": 4_000_000},
    {"name": "S22 Ultra", "price": 6_000_000},
    {"name": "iPhone 14", "price": 10_000_000},
    {"name": "Z Flip 4", "price": 15_000_000},
    {"name": "iPhone 14 Pro", "price": 20_000_000},
    {"name": "Z Fold 5", "price": 30_000_000},
    {"name": "iPhone 15", "price": 50_000_000},
    {"name": "iPhone 15 Pro", "price": 70_000_000},
    {"name": "iPhone 16", "price": 100_000_000},
    {"name": "iPhone 16 Pro", "price": 150_000_000},
    {"name": "iPhone 17", "price": 200_000_000},
    {"name": "iPhone 17 Pro", "price": 300_000_000},
    {"name": "iPhone 18", "price": 400_000_000},
    {"name": "iPhone 18 Pro", "price": 500_000_000},
    {"name": "iPhone 19", "price": 600_000_000},
    {"name": "iPhone 19 Pro", "price": 700_000_000},
    {"name": "iPhone 20", "price": 800_000_000},
    {"name": "iPhone 20 Pro", "price": 850_000_000},
    {"name": "Galaxy S23", "price": 900_000_000},
    {"name": "Galaxy S23+", "price": 925_000_000},
    {"name": "Galaxy S23 Ultra", "price": 950_000_000},
    {"name": "iPhone 21", "price": 1_000_000_000},
]

# ==========================
# ПОКАЗАТЬ СПИСОК ТЕЛЕФОНОВ
# ==========================
@router.message(lambda m: m.text and norm(m.text) == "телефоны")
async def show_phones(message: types.Message):
    categories = ["Бюджетные", "Средний класс", "Премиум", "Люкс", "Элитные"]
    text = "📱 <b>ТЕХНО</b> 📱\nДобро пожаловать в магазин ТЕХНО!\nВыберите телефон по бюджету 💸\n\n"

    for cat in categories:
        text += f"📌 <b>{cat}</b>\n"
        for idx, phone in enumerate(PHONES, start=1):
            if cat == "Бюджетные" and idx <= 6:
                text += f"{idx}. 📱 {phone['name']} — {phone['price']:,}$\n"
            elif cat == "Средний класс" and 7 <= idx <= 12:
                text += f"{idx}. 📱 {phone['name']} — {phone['price']:,}$\n"
            elif cat == "Премиум" and 13 <= idx <= 16:
                text += f"{idx}. 📱 {phone['name']} — {phone['price']:,}$\n"
            elif cat == "Люкс" and 17 <= idx <= 22:
                text += f"{idx}. 📱 {phone['name']} — {phone['price']:,}$\n"
            elif cat == "Элитные" and 23 <= idx <= 30:
                text += f"{idx}. 📱 {phone['name']} — {phone['price']:,}$\n"

    text += "\n🛒 Команды:\nКупить телефон [номер]\nПродать телефон [номер]\n"
    await message.answer(text, parse_mode="HTML")

# ==========================
# ПОКУПКА ТЕЛЕФОНА
# ==========================
@router.message(lambda m: m.text and norm(m.text).startswith("купить телефон"))
async def buy_phone(message: types.Message):
    user = message.from_user
    player = await get_player(user.id, user.first_name, f"@{user.username}" if user.username else None)

    try:
        number = int(norm(message.text).split()[-1])
    except:
        await message.answer("❌ Пример: Купить телефон [номер]")
        return

    if number <= 0 or number > len(PHONES):
        await message.answer("❌ Нет такого телефона.")
        return

    phone = PHONES[number - 1]
    if player.money < phone["price"]:
        await message.answer(f"❌ Недостаточно денег для {phone['name']}")
        return

    player.money -= phone["price"]
    props = player.property or []
    props.append({
        "type": "phone",
        "name": phone["name"],
        "price": phone["price"],
        "emoji": "📱"
    })
    player.property = props

    await save_player(player)
    # 🔹 обновляем рейтинг сразу
    await update_user_rating(player.user_id)
    await message.answer(f"✅ Вы успешно купили телефон 📱 {phone['name']} за {phone['price']:,}$!")

# ==========================
# ПРОДАЖА ТЕЛЕФОНА
# ==========================
@router.message(lambda m: m.text and norm(m.text).startswith("продать телефон"))
async def sell_phone(message: types.Message):
    user = message.from_user
    player = await get_player(user.id, user.first_name, f"@{user.username}" if user.username else None)

    phones = [p for p in player.property or [] if isinstance(p, dict) and p.get("type") == "phone"]
    if not phones:
        await message.answer("❌ У вас нет телефонов.")
        return

    try:
        number = int(norm(message.text).split()[-1])
    except:
        await message.answer("❌ Пример: Продать телефон [номер]")
        return

    if number <= 0 or number > len(phones):
        await message.answer("❌ Неверный номер телефона.")
        return

    phone = phones[number - 1]
    refund = int(phone["price"] * 0.79)
    player.money += refund
    player.property.remove(phone)

    await save_player(player)
    # 🔹 обновляем рейтинг сразу
    await update_user_rating(player.user_id)
    await message.answer(f"💰 Вы продали телефон 📱 {phone['name']} и получили {refund:,}$ назад.")