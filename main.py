# main.py
import asyncio
import logging

from aiogram import Dispatcher
from core.bot import bot
from core.dispatcher import setup_dispatcher

from database.models import init_db
from utils.rating import update_all_ratings  # ✅ добавили

CHAT_ID = -1003392460122  # ID чата для уведомления


async def main():
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(message)s"
    )

    print("\n🤖 Бот запущен — Rafi")
    print("━━━━━━━━━━━━━━━━━━━━")
    print("🚀 Статус: ONLINE")
    print("💬 Ожидаю сообщения...\n")

    # =========================
    # ИНИЦИАЛИЗАЦИЯ БД
    # =========================
    await init_db()

    # =========================
    # ПЕРЕСЧЁТ РЕЙТИНГА ВСЕМ
    # =========================
    print("🔄 Пересчитываю рейтинг всем игрокам...")
    await update_all_ratings()
    print("✅ Рейтинг обновлён")

    # =========================
    # DISPATCHER
    # =========================
    dp = Dispatcher(bot=bot)
    setup_dispatcher(dp)

    try:
        await dp.start_polling(bot)

    except KeyboardInterrupt:
        print("\n⚠️ Получен Ctrl+C, уведомляем чат...")

        try:
            await bot.send_message(CHAT_ID, "⚠️ Бот перезапускается…")
        except Exception as e:
            print(f"❌ Не удалось отправить сообщение: {e}")

    finally:
        try:
            await dp.stop_polling()
        except Exception:
            pass

        await bot.session.close()
        print("🛑 Бот выключен.")


if __name__ == "__main__":
    asyncio.run(main())