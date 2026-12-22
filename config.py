import os
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN", "8976427792:AAE2tgrGLqLejoyOzrbUXfQclksELaamX-c")
OWNER_ID = int(os.getenv("OWNER_ID", "7823717702"))
IG_APP_ID = os.getenv("IG_APP_ID", "936619743392459")
IG_SESSIONID = os.getenv("IG_SESSIONID", "")
DB_PATH = os.getenv("DB_PATH", "bot.db")
DEFAULT_DAILY_LIMIT = int(os.getenv("DEFAULT_DAILY_LIMIT", "30"))
FORCE_CHANNEL = os.getenv("FORCE_CHANNEL", "")
REQUEST_TIMEOUT = int(os.getenv("REQUEST_TIMEOUT", "25"))
MAX_RESULTS = 12
