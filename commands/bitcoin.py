from aiogram import Router, types
from utils.helpers import save_player, get_mention
from database.models import User, async_session
from sqlalchemy.future import select
import requests
import time

router = Router()

# ===========================
# Кэш курса BTC (обновляем раз в 5 часов)
# ===========================
BTC_CACHE = {"price": None, "time": 0}
BTC_CACHE_TTL = 5 * 3600  # 5 часов

def fetch_btc_price():
    """Запрос к CoinGecko API для получения курса BTC"""
    try:
        r = requests.get(
            "https://api.coingecko.com/api/v3/simple/price?ids=bitcoin&vs_currencies=usd",
            timeout=10
        )
        r.raise_for_status()
        data = r.json()
        price = float(data["bitcoin"]["usd"])
        return price
    except Exception as e:
        print("Ошибка fetch_btc_price:", e)
        return None

def get_btc_price_safe():
    """Возвращает курс BTC, обновляя кэш раз в BTC_CACHE_TTL секунд"""
    now = time.time()
    if BTC_CACHE["price"] is None or now - BTC_CACHE["time"] > BTC_CACHE_TTL:
        price = fetch_btc_price()
        if price is not None:
            BTC_CACHE["price"] = price
            BTC_CACHE["time"] = now
    return BTC_CACHE["price"]

# ===========================
# Получение игрока по user_id
# ===========================
async def get_player(user_id: int):
    async with async_session() as session:
        result = await session.execute(
            select(User).where(User.user_id == user_id)
        )
        player = result.scalar_one_or_none()
        return player

# ===========================
# Баланс BTC
# ===========================
@router.message(lambda m: m.text and m.text.lower().strip() == "биткоин")
async def btc_balance(message: types.Message):
    user = message.from_user
    player = await get_player(user.id)
    if not player:
        await message.answer("❌ Пользователь не найден.")
        return

    price = get_btc_price_safe()
    if price is None:
        await message.answer("⚠️ Не удалось получить курс BTC. Попробуйте позже.")
        return

    await message.answer(
        f"💎 {await get_mention(player.user_id)}, ваш баланс BTC:\n"
        f"💽 Биткоинов: {player.btc:.8f} BTC\n"
        f"💰 Денег: {player.money:,.2f}$\n"
        f"📈 Текущий курс BTC: {price:,.2f}$",
        parse_mode="HTML"
    )

# ===========================
# Курс BTC
# ===========================
@router.message(lambda m: m.text and m.text.lower().strip() == "биткоин курс")
async def btc_price(message: types.Message):
    price = get_btc_price_safe()
    if price is None:
        await message.answer("⚠️ Не удалось получить курс BTC. Попробуйте позже.")
        return

    user = message.from_user
    await message.answer(
        f"📈 {user.first_name}, текущий курс Bitcoin:\n"
        f"💰 1 BTC = {price:,.2f}$",
        parse_mode="HTML"
    )

# ===========================
# Купить BTC
# ===========================
@router.message(lambda m: m.text and m.text.lower().startswith("купить биткоин"))
async def btc_buy(message: types.Message):
    user = message.from_user
    player = await get_player(user.id)
    if not player:
        await message.answer("❌ Пользователь не найден.")
        return

    parts = message.text.strip().split()
    if len(parts) != 3:
        await message.answer("❌ Используйте: купить биткоин <кол-во>")
        return

    try:
        amount = float(parts[2])
        if amount <= 0:
            raise ValueError
    except:
        await message.answer("❌ Введите корректное количество BTC больше 0.")
        return

    price = get_btc_price_safe()
    if price is None:
        await message.answer("⚠️ Не удалось получить курс BTC.")
        return

    total_cost = amount * price
    if player.money < total_cost:
        await message.answer(f"❌ У вас недостаточно денег. Нужно {total_cost:,.2f}$")
        return

    player.money -= total_cost
    player.btc += amount
    await save_player(player)

    await message.answer(
        f"🎉 {await get_mention(player.user_id)}, вы купили {amount:.8f} BTC за {total_cost:,.2f}$!\n\n"
        f"💎 Новый баланс:\n"
        f"💰 Денег: {player.money:,.2f}$\n"
        f"💽 Биткоинов: {player.btc:.8f} BTC",
        parse_mode="HTML"
    )

# ===========================
# Продать BTC
# ===========================
@router.message(lambda m: m.text and m.text.lower().startswith("продать биткоин"))
async def btc_sell(message: types.Message):
    user = message.from_user
    player = await get_player(user.id)
    if not player:
        await message.answer("❌ Пользователь не найден.")
        return

    parts = message.text.strip().split()
    if len(parts) != 3:
        await message.answer("❌ Используйте: продать биткоин <кол-во>")
        return

    try:
        amount = float(parts[2])
        if amount <= 0:
            raise ValueError
    except:
        await message.answer("❌ Введите корректное количество BTC больше 0.")
        return

    if player.btc < amount:
        await message.answer(f"❌ У вас нет столько BTC. Баланс: {player.btc:.8f} BTC")
        return

    price = get_btc_price_safe()
    if price is None:
        await message.answer("⚠️ Не удалось получить курс BTC.")
        return

    total_gain = amount * price
    player.btc -= amount
    player.money += total_gain
    await save_player(player)

    await message.answer(
        f"💰 {await get_mention(player.user_id)}, вы продали {amount:.8f} BTC за {total_gain:,.2f}$!\n\n"
        f"💎 Новый баланс:\n"
        f"💰 Денег: {player.money:,.2f}$\n"
        f"💽 Биткоинов: {player.btc:.8f} BTC",
        parse_mode="HTML"
    )