from aiogram import Router, types, F
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from database.models import User
from database.db import async_session
import random

router = Router()

# =====================================================
# 🎭 RP ДЕЙСТВИЯ ПО КАТЕГОРИЯМ (ОДНО СЛОВО)
# =====================================================

RP_ACTIONS = {

    "love": {
        "поцеловать": ["💋 поцеловал(-а)"],
        "обнять": ["🤗 обнял(-а)"],
        "прижать": ["💞 прижал(-а)"],
        "погладить": ["😊 погладил(-а)"],
        "любить": ["❤️ любит"],
        "лизнуть": ["👅 лизнул(-а)"],
        "трахнуть": ["🔥 трахнул(-а)"],
        "изнасиловать": ["😈 изнасиловал(-а)"],
        "поцеловать_в_щеку": ["😘 поцеловал(-а) в щёчку"],
        "взять_за_руку": ["🤝 взял(-а) за руку"],
        "пригласить": ["🌹 пригласил(-а) на свидание"],
        "подмигнуть": ["😉 подмигнул(-а)"],
        "прошептать": ["🫦 прошептал(-а) что-то милое"],
    },

    "friends": {
        "похвалить": ["🌟 похвалил(-а)"],
        "поздравить": ["🎉 поздравил(-а)"],
        "покормить": ["🍕 покормил(-а)"],
        "угостить": ["☕ угостил(-а)"],
        "помочь": ["🛠 помог(-ла)"],
        "подарить": ["🎁 подарил(-а)"],
        "дать_пять": ["🙏 дал(-а) пять"],
        "пожать_руку": ["🤝 пожал(-а) руку"],
        "поддержать": ["💪 поддержал(-а)"],
        "успокоить": ["😌 успокоил(-а)"],
        "поблагодарить": ["🙌 поблагодарил(-а)"],
    },

    "evil": {
        "ударить": ["👊 ударил(-а)"],
        "пнуть": ["🦶 пнул(-а)"],
        "укусить": ["🐺 укусил(-а)"],
        "шлепнуть": ["🖐 шлепнул(-а)"],
        "украсть": ["👜 украл(-а)"],
        "затроллить": ["😏 затроллил(-а)"],
        "игнорить": ["🙄 проигнорил(-а)"],
        "засмеять": ["🤣 засмеял(-а)"],
        "показать_язык": ["😝 показал(-а) язык"],
        "кинуть_мем": ["📱 кинул(-а) мем"],
    },

    "fun": {
        "кусь": ["🐾 сделал(-а) кусь"],
        "испугать": ["👻 испугал(-а)"],
        "рассмешить": ["😂 рассмешил(-а)"],
        "облить": ["💦 облил(-а)"],
        "щекотать": ["😆 защекотал(-а)"],
        "пнуть_в_шутку": ["😆 шуточно пнул(-а)"],
        "уронить": ["🪦 уронил(-а)"],
        "закружить": ["🌀 закружил(-а)"],
        "покатать": ["🎢 покатал(-а)"],
        "обсыпать": ["🎉 обсыпал(-а) конфетти"],
    },

    "food": {
        "накормить_сладким": ["🍫 накормил(-а) сладким"],
        "дать_попить": ["🥤 дал(-а) попить"],
        "разлить_чай": ["🍵 разлил(-а) чай на"],
        "угостить_пиццей": ["🍕 угостил(-а) пиццей"],
        "забрать_еду": ["😈 забрал(-а) еду у"],
    },

    "magic": {
        "заколдовать": ["🧙 заколдовал(-а)"],
        "заморозить": ["🧊 заморозил(-а)"],
        "сжечь": ["🔥 сжег(-ла)"],
        "воскресить": ["✨ воскресил(-а)"],
        "телепортировать": ["🌀 телепортировал(-а)"],
    },

    "fight": {
        "атаковать": ["⚔️ атаковал(-а)"],
        "защитить": ["🛡 защитил(-а)"],
        "выстрелить": ["🔫 выстрелил(-а)"],
        "взорвать": ["💣 взорвал(-а)"],
        "нокаутировать": ["🥊 нокаутировал(-а)"],
        "убить": ["💀 убил(-а) 💀"],
        "кастрировать": ["🍌 кастрировал(-а) 🍌"],
        "пернуть": ["🤢 пернул(-а) в 🤢"],
    },

    "crazy": {
        "превратить_в_лягушку": ["🐸 превратил(-а) в лягушку"],
        "уменьшить": ["📉 уменьшил(-а)"],
        "увеличить": ["📈 увеличил(-а)"],
        "запутать": ["🌀 запутал(-а)"],
        "отправить_в_космос": ["🚀 отправил(-а) в космос"],
    },

    "school": {
        "дать_списать": ["📚 дал(-а) списать"],
        "забрать_тетрадь": ["📖 забрал(-а) тетрадь у"],
        "ответить_за": ["🧠 ответил(-а) за"],
        "разбудить": ["⏰ разбудил(-а)"],
        "прогулять": ["😎 прогулял(-а) с"],
    },

    "weird": {
        "понюхать": ["👃 понюхал(-а)"],
        "облизать_мороженое": ["🍦 облизал(-а) мороженое у"],
        "покрутить": ["🔄 покрутил(-а)"],
        "залипнуть": ["👀 залип на"],
        "исчезнуть": ["👻 исчез от"],
    }
}

# Собираем список всех команд
ALL_ACTIONS = {}
for category in RP_ACTIONS.values():
    ALL_ACTIONS.update(category)

# =====================================================
# 🎛 КНОПКИ
# =====================================================

def rp_categories_kb():
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="❤️ Любовные", callback_data="rp_love")],
        [InlineKeyboardButton(text="🟢 Дружеские", callback_data="rp_friends")],
        [InlineKeyboardButton(text="😈 Злые", callback_data="rp_evil")],
        [InlineKeyboardButton(text="😂 Смешные", callback_data="rp_fun")],
        [InlineKeyboardButton(text="🧙 Магия", callback_data="rp_magic")],
        [InlineKeyboardButton(text="⚔️ Боевые", callback_data="rp_fight")],
    ])
    return kb


def back_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="⬅️ Назад", callback_data="rp_back")]
    ])

# =====================================================
# 📜 МЕНЮ РП
# =====================================================

@router.message(F.text.lower() == "рп")
async def rp_menu(message: types.Message):
    await message.answer(
        "🎭 <b>RP меню</b>\n\nВыберите категорию:",
        parse_mode="HTML",
        reply_markup=rp_categories_kb()
    )

# =====================================================
# 🔙 НАЗАД
# =====================================================

@router.callback_query(F.data == "rp_back")
async def rp_back(callback: types.CallbackQuery):
    await callback.message.edit_text(
        "🎭 <b>RP меню</b>\n\nВыберите категорию:",
        parse_mode="HTML",
        reply_markup=rp_categories_kb()
    )

# =====================================================
# 📜 СПИСОК КОМАНД
# =====================================================

@router.callback_query(F.data.startswith("rp_"))
async def rp_category(callback: types.CallbackQuery):
    category = callback.data.split("_")[1]

    if category not in RP_ACTIONS:
        return

    commands = RP_ACTIONS[category]

    text = "🎭 <b>Список RP команд</b>\n\n"
    text += "<blockquote>\n"

    for cmd in commands:
        text += f"▫️ <code>{cmd}</code>\n"

    text += "</blockquote>\n"
    text += "💡 Использование:\n"
    text += "<code>обнять @user</code>\n"
    text += "или ответом на сообщение"

    await callback.message.edit_text(
        text,
        parse_mode="HTML",
        reply_markup=back_kb()
    )

# =====================================================
# 👤 ПОЛЬЗОВАТЕЛЬ
# =====================================================

async def get_or_create_user(user):
    async with async_session() as session:
        result = await session.execute(
            User.__table__.select().where(User.user_id == user.id)
        )
        player = result.fetchone()

        if not player:
            player = User(
                user_id=user.id,
                username=user.first_name,
                tg_username=user.username or ""
            )
            session.add(player)
            await session.commit()
            await session.refresh(player)

        return player

# =====================================================
# 🔎 ПОИСК ИГРОКА
# =====================================================

async def find_player_by_name(name: str):
    async with async_session() as session:
        name = name.lower().lstrip("@").strip()
        result = await session.execute(
            User.__table__.select().where(
                (User.nickname.ilike(name)) |
                (User.username.ilike(name)) |
                (User.tg_username.ilike(f"@{name}"))
            )
        )
        player = result.fetchone()
        return player

# =====================================================
# 🎭 РП ДЕЙСТВИЕ
# =====================================================

@router.message(lambda m: m.text and m.text.lower().split()[0] in ALL_ACTIONS)
async def rp_action(message: types.Message):
    action_key = message.text.lower().split()[0]
    action_text = random.choice(ALL_ACTIONS[action_key])

    from_player = await get_or_create_user(message.from_user)
    from_name = from_player.nickname or from_player.username or message.from_user.first_name
    from_mention = f'<a href="tg://user?id={message.from_user.id}">{from_name}</a>'

    target_player = None
    target_user_id = None

    if message.reply_to_message:
        reply_user = message.reply_to_message.from_user
        target_player = await get_or_create_user(reply_user)
        target_user_id = reply_user.id
    else:
        parts = message.text.split(maxsplit=1)
        if len(parts) >= 2:
            target_player = await find_player_by_name(parts[1])
            target_user_id = target_player.user_id if target_player else None

    if not target_player:
        await message.answer("❌ Укажите цель: ответом или @username")
        return

    target_name = target_player.nickname or target_player.username or "Игрок"
    target_mention = f'<a href="tg://user?id={target_user_id}">{target_name}</a>'

    text = f"💬 <blockquote>{from_mention} {action_text} {target_mention}</blockquote>"

    await message.answer(
        text,
        parse_mode="HTML",
        reply_to_message_id=message.message_id
    )
