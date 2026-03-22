from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message
from keyboards.menu_keyboards import menu_categories

router = Router()


@router.message(Command("menu"))
@router.message(Command("help"))
async def menu_cmd(message: Message):
    user = message.from_user
    mention = f'<a href="tg://user?id={user.id}">{user.first_name}</a>'

    line = "- - - - - - - - - - - - - - - - - - - - - - - - - - - - - - "

    text = (
        f"👋 <b>{mention}, выбери категорию команд:</b>\n\n"

        f"📖 <b>КОМАНДЫ ПОМОЩИ</b>\n"
        f"{line}\n"
        f"<blockquote>ℹ️ Здесь собраны все команды и их обозначения, которые могут вам понадобиться</blockquote>"
        f"{line}\n"

        f"💬<a href='https://t.me/RafiChatfirst'><b>Общий чат</b></a>\n"
        f"🛠<a href='https://t.me/RafiSupportHelp'><b>Техподдержка [24/7]</b></a>\n"
        f"{line}"
    )

    await message.answer(
        text,
        reply_markup=menu_categories(),
        disable_web_page_preview=True
    )
