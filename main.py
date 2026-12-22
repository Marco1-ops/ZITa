import logging

from telegram import BotCommand, Update
from telegram.ext import (
    Application, CallbackQueryHandler, CommandHandler, MessageHandler, filters,
)

import db
from bot import admin_handlers as ad
from bot import user_handlers as uh
from config import BOT_TOKEN, OWNER_ID
from utils.http import close_session

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("bot")


async def post_init(app: Application):
    me = await app.bot.get_me()
    log.info("✅ البوت يعمل: @%s (id=%s)", me.username, me.id)
    log.info("👑 المالك: %s", OWNER_ID)
    await app.bot.set_my_commands([BotCommand("start", "القائمة الرئيسية")])
    try:
        await app.bot.send_message(
            OWNER_ID,
            f"✅ تم تشغيل البوت\n@{me.username}\nكل شيء جاهز — افتح لوحة التحكم.",
        )
    except Exception as e:
        log.warning("تعذّر مراسلة المالك: %s", e)


async def post_shutdown(app: Application):
    await close_session()


async def on_text(update: Update, ctx):
    uid = update.effective_user.id
    u = update.effective_user
    await db.upsert_user(uid, u.username, u.first_name)
    if await db.is_admin(uid):
        if await ad.on_admin_text(update, ctx):
            return
    await uh.on_text(update, ctx)


async def on_callback(update: Update, ctx):
    u = update.effective_user
    await db.upsert_user(u.id, u.username, u.first_name)
    await db.log(f"cb {u.id} {update.callback_query.data}")
    await router(update, ctx)


async def router(update: Update, ctx):
    data = update.callback_query.data

    if data.startswith("ad:"):
        parts = data.split(":")
        key = parts[1]
        table = {
            "panel": ad.panel, "stats": ad.stats, "logs": ad.logs, "users": ad.users,
            "bc": ad.broadcast, "addadmin": ad.add_admin, "admins": ad.admins,
            "ban": ad.ban, "mk": ad.make_admin, "feat": ad.features,
            "ftoggle": ad.feat_toggle, "cfg": ad.settings, "setlimit": ad.set_limit,
            "maint": ad.maint, "restart": ad.restart,
        }
        if key in table:
            await table[key](update, ctx)
        return

    if data.startswith("nav:"):
        await uh.nav(update, ctx)
        return
    if data == "info":
        await uh.about(update, ctx)
        return
    if data == "me":
        await uh.me(update, ctx)
        return
    if data.startswith("vr:get:"):
        await virus(update, ctx)
        return
    if data.startswith("vr:"):
        await uh.nav(update, ctx)
        return
    await uh.ask(update, ctx)


async def virus(update: Update, ctx):
    q = update.callback_query
    await q.answer()
    key = q.data.split(":")[2]
    item = SCRIPTS.get(key)
    if not item:
        return
    label, ext, code = item
    await q.message.reply_text(f"*{label}*\n```{ext}\n{code}\n```", parse_mode="Markdown",
                               reply_markup=kb_back_vr())


def kb_back_vr():
    from bot.keyboards import vr_menu
    return vr_menu()


def build() -> Application:
    db.init()
    app = (
        Application.builder()
        .token(BOT_TOKEN)
        .post_init(post_init)
        .post_shutdown(post_shutdown)
        .build()
    )
    app.add_handler(CommandHandler("start", uh.start))
    app.add_handler(CallbackQueryHandler(on_callback))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, on_text))
    return app


if __name__ == "__main__":
    from services.virus_gen import SCRIPTS
    build().run_polling(drop_pending_updates=True)
