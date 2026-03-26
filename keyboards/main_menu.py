from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

def start_keyboard() -> InlineKeyboardMarkup:
    """
    Главная стартовая клавиатура для бота:
    - Добавление бота в чат
    - Ссылки на чат, поддержку и канал
    """
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        # 🔹 Добавить бота в чат
        [
            InlineKeyboardButton(
                text="➕ Добавить бота в чат",
                url="https://t.me/RafiGamebot?startgroup=true"
            )
        ],
        # 🔹 Чат и поддержка
        [
            InlineKeyboardButton(
                text="💬 Общая беседа",
                url="https://t.me/RafiChatfirst"
            ),
            InlineKeyboardButton(
                text="🛠 Support",
                url="https://t.me/RafiSupportHelp"
            )
        ],
        # 🔹 Канал
        [
            InlineKeyboardButton(
                text="📢 Наш канал",
                url="https://t.me/RafiNews"
            )
        ]
    ])
    return keyboard
