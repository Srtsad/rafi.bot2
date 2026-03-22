import os
from dotenv import load_dotenv

# ================================
# ЗАГРУЗКА .env
# ================================
load_dotenv()

# ================================
# TELEGRAM BOT
# ================================
BOT_TOKEN = os.getenv("BOT_TOKEN")

if not BOT_TOKEN:
    raise ValueError("❌ BOT_TOKEN не найден в .env")

# ================================
# POSTGRESQL
# ================================

# Railway обычно даёт DATABASE_URL
DATABASE_URL = os.getenv("DATABASE_URL")

# Если DATABASE_URL нет — собираем из параметров
if not DATABASE_URL:
    DB_HOST = os.getenv("DB_HOST", "localhost")
    DB_PORT = int(os.getenv("DB_PORT", 5432))
    DB_USER = os.getenv("DB_USER", "postgres")
    DB_PASSWORD = os.getenv("DB_PASSWORD", "")
    DB_NAME = os.getenv("DB_NAME", "bot_db")

    DATABASE_URL = f"postgresql+asyncpg://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"

# Иногда Railway даёт URL без asyncpg
if DATABASE_URL.startswith("postgresql://"):
    DATABASE_URL = DATABASE_URL.replace("postgresql://", "postgresql+asyncpg://")

# ================================
# LOGGING
# ================================
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")

# ================================
# ADMINS
# ================================
ADMINS = [
    int(admin.strip())
    for admin in os.getenv("ADMINS", "").split(",")
    if admin.strip()
]

# ================================
# ПРОВЕРКА
# ================================
print("✅ Конфиг загружен")
print(f"LOG_LEVEL: {LOG_LEVEL}")
print(f"ADMINS: {ADMINS}")
print(f"DATABASE_URL: {DATABASE_URL[:30]}...")