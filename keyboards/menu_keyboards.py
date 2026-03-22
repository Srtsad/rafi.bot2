from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton


def menu_categories() -> InlineKeyboardMarkup:
    """
    Основное меню категорий с callback_data для навигации
    """
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="💡 Основное", callback_data="cat_main"),
            InlineKeyboardButton(text="🎮 Игры", callback_data="cat_games")
        ],
        [
            InlineKeyboardButton(text="⛳ Развлекательное", callback_data="cat_fun"),
            InlineKeyboardButton(text="🏰 Кланы", callback_data="cat_clans")
        ]
    ])
    return keyboard


def back_button() -> InlineKeyboardMarkup:
    """
    Кнопка для возврата в главное меню
    """
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🔙 Назад", callback_data="back_to_menu")]
    ])
    return keyboard
