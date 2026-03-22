from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

# ==========================
# Кнопки профиля
# ==========================
def profile_buttons(user_id: int) -> InlineKeyboardMarkup:
    """
    Кнопки профиля: Имущество и Бизнес
    callback_data содержит user_id для идентификации игрока в БД
    """
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(
                text="🏡 Имущество",
                callback_data=f"profile_property:{user_id}"
            )
        ],
        [
            InlineKeyboardButton(
                text="💼 Бизнес",
                callback_data=f"profile_business:{user_id}"
            )
        ]
    ])
    return keyboard


def back_to_profile(user_id: int) -> InlineKeyboardMarkup:
    """
    Кнопка возврата в профиль
    callback_data содержит user_id для загрузки данных из БД
    """
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(
                text="🔙 Назад к профилю",
                callback_data=f"profile_back:{user_id}"
            )
        ]
    ])
    return keyboard