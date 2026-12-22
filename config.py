import os

try:
    from dotenv import load_dotenv

    load_dotenv()
except Exception:
    pass

# ---------- البوت ----------
BOT_TOKEN = os.getenv("BOT_TOKEN") or "8976427792:AAE2tgrGLqLejoyOzrbUXfQclksELaamX-c"
OWNER_ID = int(os.getenv("OWNER_ID") or "7823717702")

# ---------- إعدادات ----------
IG_APP_ID = os.getenv("IG_APP_ID") or "936619743392459"
IG_SESSIONID = os.getenv("IG_SESSIONID") or ""
DB_PATH = os.getenv("DB_PATH") or "bot.db"
DEFAULT_DAILY_LIMIT = int(os.getenv("DEFAULT_DAILY_LIMIT") or "30")
FORCE_CHANNEL = os.getenv("FORCE_CHANNEL") or ""
REQUEST_TIMEOUT = int(os.getenv("REQUEST_TIMEOUT") or "25")
MAX_RESULTS = 12
