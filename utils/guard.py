from telegram import Update
from telegram.constants import ParseMode
from telegram.ext import ContextTypes

import db
from bot import keyboards as kb

FEATURES = {
    "ig": "إنستغرام",
    "tt": "تيك توك",
    "ph": "الأرقام",
    "tg": "تلغرام",
    "vr": "الفيروسات",
}


async def gate(update: Update, ctx: ContextTypes.DEFAULT_TYPE, feature: str) -> bool:
    """يرجع True إذا سُمح بالمرور، وإلا يرد بالسبب."""
    q = update.callback_query
    uid = update.effective_user.id
    msg_target = q.message if q else update.effective_message

    user = await db.get_user(uid)
    if user and user["banned"] and uid != 7823717702:
        await msg_target.reply_text("🚫 حسابك محظور من استخدام البوت.")
        return False

    if await db.get_setting("maintenance") == "1" and not await db.is_admin(uid):
        await msg_target.reply_text("🛠️ البوت في وضع الصيانة حاليًا. جرّب لاحقًا.")
        return False

    if await db.get_setting(f"feat_{feature}") == "0" and not await db.is_admin(uid):
        await msg_target.reply_text(f"⛔ أداة {FEATURES[feature]} متوقفة مؤقتًا.")
        return False

    if not await db.is_admin(uid):
        limit = int(await db.get_setting("daily_limit", "30"))
        if limit > 0 and await db.used(uid, feature) >= limit:
            await msg_target.reply_text(
                f"📊 وصلت الحد اليومي ({limit}) لأداة {FEATURES[feature]}.\nيتجدد غدًا."
            )
            return False

    return True


async def charge(uid: int, feature: str):
    if not await db.is_admin(uid):
        await db.inc_usage(uid, feature)
