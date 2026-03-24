# commands/planes.py
from aiogram import Router, types
from utils.helpers import get_player, save_player
from utils.rating import update_user_rating
router = Router()

# нормализация текста (ё=е)
def norm(text: str):
    return text.lower().replace("ё", "е")

# ==========================
# СПИСОК САМОЛЁТОВ
# ==========================
PLANES = [
    {"name": "✈ Лёгкий дельтаплан", "price": 2_000_000},
    {"name": "✈ Планер", "price": 10_000_000},
    {"name": "✈ Cessna 172", "price": 20_000_000},
    {"name": "✈ Piper PA-28", "price": 50_000_000},
    {"name": "✈ Cirrus SR22", "price": 100_000_000},
    {"name": "✈ Pilatus PC-12", "price": 240_000_000},
    {"name": "✈ Cessna Citation M2", "price": 500_000_000},
    {"name": "✈ Embraer Phenom 300", "price": 1_000_000_000},
    {"name": "✈ Gulfstream G200", "price": 1_600_000_000},
    {"name": "✈ Bombardier Challenger 350", "price": 2_600_000_000},
]

# ==========================
# СПИСОК САМОЛЁТОВ
# ==========================
@router.message(lambda m: m.text and norm(m.text) in ["самолет", "самолеты", "самолёт", "самолёты"])
async def planes_list(message: types.Message):
    text = "✈ <b>AVIASALON</b> ✈\nВыберите самолёт по бюджету 💸\n\n"
    for idx, plane in enumerate(PLANES, start=1):
        text += f"{idx}. {plane['name']} — {plane['price']:,}$\n"
    text += "\n🛒 Команды:\nКупить самолёт [номер]\nПродать самолёт [номер]\n"
    await message.answer(text, parse_mode="HTML")

# ==========================
# ПОКУПКА САМОЛЁТА
# ==========================
@router.message(lambda m: m.text and (norm(m.text).startswith("купить самолет") or norm(m.text).startswith("купить самолёт")))
async def buy_plane(message: types.Message):
    user = message.from_user
    player = await get_player(user.id, user.first_name, f"@{user.username}" if user.username else None)

    try:
        number = int(norm(message.text).split()[-1])
    except:
        await message.answer("❌ Пример: Купить самолёт [номер]")
        return

    if number <= 0 or number > len(PLANES):
        await message.answer("❌ Нет такого самолёта.")
        return

    plane = PLANES[number - 1]
    if player.money < plane["price"]:
        await message.answer(f"❌ Недостаточно денег для {plane['name']}")
        return

    player.money -= plane["price"]
    props = player.property or []
    props.append({
        "type": "plane",
        "name": plane["name"],
        "price": plane["price"]
    })
    player.property = props

    await save_player(player)
    # 🔹 обновляем рейтинг сразу
    await update_user_rating(player.user_id)
    await message.answer(f"✅ Вы успешно купили самолёт {plane['name']} за {plane['price']:,}$!")

# ==========================
# ПРОДАЖА САМОЛЁТА
# ==========================
@router.message(lambda m: m.text and (norm(m.text).startswith("продать самолет") or norm(m.text).startswith("продать самолёт")))
async def sell_plane(message: types.Message):
    user = message.from_user
    player = await get_player(user.id, user.first_name, f"@{user.username}" if user.username else None)

    planes = [p for p in player.property or [] if isinstance(p, dict) and p.get("type") == "plane"]
    if not planes:
        await message.answer("❌ У вас нет самолётов.")
        return

    try:
        number = int(norm(message.text).split()[-1])
    except:
        await message.answer("❌ Пример: Продать самолёт [номер]")
        return

    if number <= 0 or number > len(planes):
        await message.answer("❌ Неверный номер самолёта.")
        return

    plane = planes[number - 1]
    refund = int(plane["price"] * 0.79)
    player.money += refund
    player.property.remove(plane)

    await save_player(player)
    # 🔹 обновляем рейтинг сразу
    await update_user_rating(player.user_id)
    await message.answer(f"💰 Вы продали самолёт {plane['name']} и получили {refund:,}$ назад.")