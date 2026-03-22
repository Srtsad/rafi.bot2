from aiogram import Router
from aiogram.types import CallbackQuery
from keyboards.menu_keyboards import menu_categories, back_button
from html import escape  # импорт для безопасного отображения HTML

router = Router()

CHAT_LINK = "https://t.me/RafiChatfirst"
SUPPORT_LINK = "https://t.me/RafiSupportHelp"

line = "- - - - - - - - - - - - - - - - - - - - - - - - - - - - - - "

# ==============================
# ВСПОМОГАТЕЛЬНЫЕ ФУНКЦИИ
# ==============================

def get_click_name(user):
    name = user.first_name or "Игрок"
    return f'<a href="tg://user?id={user.id}">{name}</a>'

async def edit_call_message(call: CallbackQuery, text: str):
    await call.message.edit_text(
        text,
        reply_markup=back_button(),
        disable_web_page_preview=True
    )
    await call.answer()

# ==============================
# ОСНОВНЫЕ КОМАНДЫ
# ==============================

@router.callback_query(lambda c: c.data == "cat_main")
async def main_menu(call: CallbackQuery):

    name = get_click_name(call.from_user)

    text = (
        f"👤 <b>{name}</b> | Основные команды\n"
        f"{line}\n"

        f"🏆 <b>Рейтинг и профиль</b>\n"
        f"{line}\n"
        "🏆 Топы\n"
        "📒 Профиль\n"
        "👨 Мой ник\n"
        "💢 Сменить ник [новый]\n"
        "🏆 Мой статус\n"
        "👑 Рейтинг\n"

        f"{line}\n"
        f"⚡ <b>Ресурсы</b>\n"
        f"{line}\n"
        "⚡ Энергия\n"
        "💫 Мой лимит\n"
        "💈 Бонус\n"

        f"{line}\n"
        f"💰 <b>Финансы</b>\n"
        f"{line}\n"
        "💸 Баланс\n"
        "💷 Казна\n"
        "💰 Банк [положить/снять] [сумма]\n"
        "💵 Депозит [положить/снять] [сумма]\n"
        "🤝 Дать [сумма]\n"

        f"{line}\n"
        f"🧾 <b>Имущество</b>\n"
        f"{line}\n"
        "🚗 Машины\n"
        "📱 Телефоны\n"
        "✈ Самолёты\n"
        "🛥 Яхты\n"
        "🚁 Вертолёты\n"
        "🏠 Дома\n"
        "📦 Инвентарь\n"

        f"{line}\n"
        f"🪙 <b>Биткоин</b>\n"
        f"{line}\n"
        "🪙 Биткоин\n"
        "📊 Курс биткоина\n"
        "💱 Купить / Продать биткоин\n"

        f"{line}\n"
        f"🏢 Ограбить мэрию\n"

        f"{line}\n"
        f"💭 <a href='{CHAT_LINK}'>Беседа игроков</a>\n"
    )

    await edit_call_message(call, text)

# ==============================
# ИГРЫ
# ==============================

@router.callback_query(lambda c: c.data == "cat_games")
async def games_menu(call: CallbackQuery):

    name = get_click_name(call.from_user)

    text = (
        f"🎮 <b>{name}</b> | Игровые команды\n"
        f"{line}\n"

        f"🏆 <b>Топы</b>\n"
        f"{line}\n"

        f"{line}\n"
        f"🎰 <b>Азарт</b>\n"
        f"{line}\n"
        "🎮 Спин [ставка]\n"
        "🎲 Кубик [число] [ставка]\n"
        "🏀 Баскетбол [ставка]\n"
        "🎯 Дартс [ставка]\n"
        "🎳 Боулинг [ставка]\n"
        "📉 Трейд [вверх/вниз] [ставка]\n"
        "🎰 Казино [ставка]\n"

        f"{line}\n"
        f"🔫 <b>Дуэли</b>\n"
        f"{line}\n"
        "🤴 Топ дуэлей\n"
        "🔫 Дуэль [ID]\n"
        "💣 Отменить дуэль\n"
        "🏳️ Сдаться\n"

        f"{line}\n"
        f"💒 <b>Браки</b>\n"
        f"{line}\n"
        "💖 Свадьба [ID]\n"
        "💔 Развод\n"
        "💌 Мой брак\n"
    )

    await edit_call_message(call, text)

@router.callback_query(lambda c: c.data == "cat_fun")
async def fun_menu(call: CallbackQuery):

    # Клиабельный ник или "Игрок"
    name = get_click_name(call.from_user)

    text = (
        f"🎭 {name} | Развлечения\n"  # <--- Кликабельный ник
        f"{line}\n"

        f"🏢 <b>Бизнес</b>\n"
        f"{line}\n"
        "💵 Пример - Купить [Ларёк]\n"
        "📉 Пример - Мой/моя [Ларёк]\n"
        "🧾 Список бизнесов\n"
        "💼 Форбс\n"
        "💵 Вывести - [Бизнес счёт]\n"

        f"{line}\n"
        f"⛏ <b>Добыча</b>\n"
        f"{line}\n"
        "🪨 Шахта\n"
        "📊 Курс руды\n"
        "⛏ Копать руду\n"
        "🚚 Продать руду\n"

        f"{line}\n"
        "<s>📦 Кейсы</s>\n"
        "<s>🛒 Купить кейс</s>\n"
        "<s>🔐 Открыть кейс</s>\n"
        f"{line}\n"

        f"🌿 <b>Ферма</b>\n"
        "🌿 Открыть ферму\n"
        "🪧 Моя ферма\n"
        "<s>💦 Полив</s>\n"
        "⚗ Создать зелье\n"

        f"{line}\n"
        f"🪶 <b>Охота</b>\n"
        f"{line}\n"
        "🎯 Охота помощь\n"
        "🔫 Стрелять\n"
        "📦 Купить [ПТ,Нож,Ружье,Жилет..]\n"
        "🪶 Курс добыча\n"
    )
    await edit_call_message(call, text)

# ==============================
# КЛАНЫ
# ==============================

@router.callback_query(lambda c: c.data == "cat_clans")
async def clans_menu(call: CallbackQuery):

    name = get_click_name(call.from_user)

    text = (
        f"┌─[ {name} ] └─, клановые команды:\n\n"
        f"{line}\n"
        f"<b>🗂 Общие команды:</b>\n"
        f"{line}\n"
        "   💡 Мой клан - информация\n"
        "   🏆 Клан топ - рейтинг кланов\n"
        "   Клан пригласить [ID] - пригласить\n"
        "   🙋‍♂ Клан вступить [ID клана] - вступить\n"
        "   📛 Клан исключить [ID] - исключает\n"
        "   🚷 Клан выйти - выйти из клана\n"
        "   💰 Клан казна - состояние казны\n"
        "   💵 Клан казна [сумма] - положит\n\n"
        "   💵 Клан казна снять [сумма] - снять\n"
        f"{line}\n"
        f"<b>⚙ Создание и настройка кланов:</b>\n"
        f"{line}\n"
        "   ⚙ Клан создать - стоимость 50.000.000$\n"
        "   ⤴ Клан настройки - информация\n"
        "   📥 Клан настройки приглашение [1-4]\n"
        "   💢 Клан настройки кик [1-4]\n"
        "   🔰 Клан настройки ранги [1-4]\n"
        "   💵 Клан настройки казна [1-4]\n"
        "   ✏ Клан настройки название [1-4]\n"
        "   🔐 Клан настройки тип [закрытый/открытый]\n\n"

        f"{line}\n"
        f"<b>🔎 Управление кланом:</b>\n"
        f"{line}\n"
        "   ✏ Клан название [название] - изменить название клана\n"
        "   ⤴ Клан повысить [ID] - повысить\n"
        "   ⤵ Клан понизить [ID] - понизить\n"
        "   👑 Клан передать [ID] - передать клан\n"
        "   📛 Клан удалить - удалить клан\n\n"

        f"{line}\n"
        f"<b>⚔ Клановые сражения:</b>\n"
        f"{line}\n"
        "   🛡 Клан состав - состав клана\n"
        "   📛 Состав кик [ID] - исключить из состава\n"
        "   ✅ Состав принять [ID] - принять в состав\n"
        "   🏹 Клан вызов [ID клана] - бросить вызов другому клану\n\n"

        f"{line}\n"
        f"<b>📜 Будьте осторожнее с командами повышения и понижения, "
        "повысив игрока до определенного статуса он сможет изменять название клана и управлять им.</b>"
    )

    await edit_call_message(call, text)

# ==============================
# КНОПКА НАЗАД
# ==============================

@router.callback_query(lambda c: c.data == "back_to_menu")
async def back(call: CallbackQuery):

    user = call.from_user
    mention = f'<a href="tg://user?id={user.id}">{user.first_name}</a>'

    text = (
        f"👋 <b>{mention}, выбери категорию команд:</b>\n\n"

        f"📖 <b>КОМАНДЫ ПОМОЩИ</b>\n"
        f"{line}\n"
        f"<blockquote>ℹ️ Здесь собраны все команды и их обозначения, которые могут вам понадобиться</blockquote>"
        f"{line}\n"

        f"💬 <a href='{CHAT_LINK}'><b>Общий чат</b></a>\n"
        f"🛠 <a href='{SUPPORT_LINK}'><b>Техподдержка [24/7]</b></a>\n"
        f"{line}"
    )

    await call.message.edit_text(
        text,
        reply_markup=menu_categories(),
        disable_web_page_preview=True
    )

    await call.answer()