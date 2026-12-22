import html
import time

from telegram import Update
from telegram.constants import ParseMode
from telegram.ext import ContextTypes

import db
from bot import keyboards as kb
from bot import texts as tx
from services.virus_gen import SCRIPTS


async def panel(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    if not await db.is_admin(update.effective_user.id):
        await q.answer("للمشرفين فقط", show_alert=True)
        return
    await q.edit_message_text(tx.ADMIN_PANEL, parse_mode=ParseMode.MARKDOWN, reply_markup=kb.admin_panel())


async def stats(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    total = await db.count_users()
    today = await db.total_usage_today()
    tops = await db.top_features()
    top_txt = "\n".join(f"• {r['feature']}: {r['n']}" for r in tops) or "—"
    await q.edit_message_text(
        f"*📊 الإحصائيات*\n\n👥 المستخدمون: `{total}`\n⚡ العمليات اليوم: `{today}`\n\n"
        f"*الأكثر استخدامًا اليوم*\n{top_txt}",
        parse_mode=ParseMode.MARKDOWN, reply_markup=kb.back("ad:panel"),
    )


async def logs(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    rows = await db.recent_logs(20)
    body = "\n".join(
        f"`{time.strftime('%m-%d %H:%M', time.localtime(r['ts']))}` {html.escape(r['text'][:70])}" for r in rows
    ) or "—"
    await q.edit_message_text(f"*🪵 آخر الأحداث*\n\n{body}", parse_mode=ParseMode.MARKDOWN,
                              reply_markup=kb.back("ad:panel"))


async def users(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    rows = await db.recent_users(12)
    body = "\n".join(
        f"`{r['id']}` · @{html.escape(r['username'] or '—')} {'🚫' if r['banned'] else ''}" for r in rows
    ) or "—"
    await q.edit_message_text(f"*👥 آخر المستخدمين*\n\n{body}\n\nأرسل ID أو يوزر للبحث:",
                              parse_mode=ParseMode.MARKDOWN, reply_markup=kb.back("ad:panel"))
    ctx.user_data["ad_state"] = "find"


async def on_admin_text(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> bool:
    """يرجع True إذا استهلك النص."""
    state = ctx.user_data.get("ad_state")
    if not state:
        return False
    value = update.message.text.strip()
    uid = update.effective_user.id

    if state == "find":
        u = await db.find_user(value)
        ctx.user_data.pop("ad_state", None)
        if not u:
            await update.message.reply_text("❌ غير موجود.", reply_markup=kb.back("ad:panel"))
            return True
        await update.message.reply_text(
            f"👤 `{u['id']}`\n@{html.escape(u['username'] or '—')}\n"
            f"{html.escape(u['first_name'] or '')}\n🚫 محظور: {'نعم' if u['banned'] else 'لا'}",
            parse_mode=ParseMode.MARKDOWN, reply_markup=kb.user_row(u["id"], bool(u["banned"])),
        )
        return True

    if state == "broadcast":
        ctx.user_data.pop("ad_state", None)
        users_list = await db.all_users()
        ok = fail = 0
        status = await update.message.reply_text(f"📢 بدء الإرسال إلى {len(users_list)}...")
        for i, row in enumerate(users_list, 1):
            try:
                await ctx.bot.copy_message(row["id"], update.effective_chat.id, update.message.message_id)
                ok += 1
            except Exception:
                fail += 1
            if i % 25 == 0:
                await status.edit_text(f"⏳ {i}/{len(users_list)} · ✅{ok} ❌{fail}")
        await status.edit_text(f"✅ تم · نجح {ok} · فشل {fail}", reply_markup=kb.back("ad:panel"))
        await db.log(f"broadcast by {uid}: ok={ok} fail={fail}")
        return True

    if state == "addadmin":
        ctx.user_data.pop("ad_state", None)
        if not value.lstrip("-").isdigit():
            await update.message.reply_text("❌ أرسل ID رقمي.", reply_markup=kb.back("ad:panel"))
            return True
        await db.set_admin(int(value), True)
        await db.log(f"admin added {value} by {uid}")
        await update.message.reply_text(f"✅ أصبح `{value}` مشرفًا.", parse_mode=ParseMode.MARKDOWN,
                                        reply_markup=kb.back("ad:panel"))
        return True

    if state == "setlimit":
        ctx.user_data.pop("ad_state", None)
        if not value.isdigit():
            await update.message.reply_text("❌ أرسل رقمًا.", reply_markup=kb.back("ad:panel"))
            return True
        await db.set_setting("daily_limit", int(value))
        await db.log(f"limit={value} by {uid}")
        await update.message.reply_text(f"✅ الحد اليومي: `{value}` (0 = بلا حد).",
                                        parse_mode=ParseMode.MARKDOWN, reply_markup=kb.back("ad:panel"))
        return True
    return False


async def broadcast(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    ctx.user_data["ad_state"] = "broadcast"
    await q.message.reply_text("📢 أرسل الرسالة التي تريد إذاعتها (نص/صورة/فيديو):",
                               reply_markup=kb.back("ad:panel"))


async def add_admin(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    ctx.user_data["ad_state"] = "addadmin"
    await q.message.reply_text("➕ أرسل ID المستخدم:", reply_markup=kb.back("ad:panel"))


async def admins(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    rows = await db.admins()
    body = "\n".join(f"`{r['id']}` · {html.escape(r['first_name'] or '')}" for r in rows) or "—"
    await q.edit_message_text(f"*🧑‍⚖️ المشرفون*\n\n{body}", parse_mode=ParseMode.MARKDOWN,
                              reply_markup=kb.back("ad:panel"))


async def ban(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    uid = int(q.data.split(":")[2])
    u = await db.get_user(uid)
    if not u:
        return
    await db.set_banned(uid, not bool(u["banned"]))
    await db.log(f"ban toggle {uid}")
    await q.edit_message_text(
        f"👤 `{uid}` — {'🚫 محظور الآن' if not u['banned'] else '♻️ مرفوع الحظر'}",
        parse_mode=ParseMode.MARKDOWN, reply_markup=kb.user_row(uid, not bool(u["banned"])),
    )


async def make_admin(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    uid = int(q.data.split(":")[2])
    await db.set_admin(uid, True)
    await db.log(f"admin {uid}")
    await q.edit_message_text(f"✅ `{uid}` أصبح مشرفًا.", parse_mode=ParseMode.MARKDOWN,
                              reply_markup=kb.user_row(uid, False))


async def features(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    states = {k: await db.get_setting(f"feat_{k}", "1") for k in ("ig", "tt", "ph", "tg", "vr")}
    await q.edit_message_text("*🎛️ تشغيل/إيقاف الأدوات*\nاضغط للتبديل:", parse_mode=ParseMode.MARKDOWN,
                              reply_markup=kb.features_kb(states))


async def feat_toggle(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    key = q.data.split(":")[2]
    cur = await db.get_setting(f"feat_{key}", "1")
    await db.set_setting(f"feat_{key}", "0" if cur == "1" else "1")
    await db.log(f"feat_{key}={0 if cur == '1' else 1}")
    states = {k: await db.get_setting(f"feat_{k}", "1") for k in ("ig", "tt", "ph", "tg", "vr")}
    await q.edit_message_reply_markup(kb.features_kb(states))


async def settings(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    maint = await db.get_setting("maintenance") == "1"
    limit = await db.get_setting("daily_limit", "30")
    await q.edit_message_text(f"*⚙️ الإعدادات*\n\nالحد اليومي: `{limit}`\nالصيانة: {'مفعّلة' if maint else 'مطفأة'}",
                              parse_mode=ParseMode.MARKDOWN, reply_markup=kb.settings_kb(maint))


async def set_limit(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    ctx.user_data["ad_state"] = "setlimit"
    await q.message.reply_text("🔢 أرسل الحد اليومي الجديد (0 = بلا حد):", reply_markup=kb.back("ad:panel"))


async def maint(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    cur = await db.get_setting("maintenance", "0")
    await db.set_setting("maintenance", "0" if cur == "1" else "1")
    await db.log(f"maintenance={0 if cur == '1' else 1}")
    await settings(update, ctx)


async def restart(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer("جاري الإعادة...")
    await q.edit_message_text("♻️ إعادة تشغيل البوت...")
    import os, sys
    await db.log("restart")
    os.execv(sys.executable, [sys.executable] + sys.argv)
