import html

from telegram import ForceReply, Update
from telegram.constants import ParseMode
from telegram.ext import ContextTypes

import db
from bot import keyboards as kb
from bot import texts as tx
from config import BOT_TOKEN, MAX_RESULTS
from services import instagram, phone, telegram_lookup, tiktok
from utils.guard import charge, gate


async def start(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    u = update.effective_user
    await db.upsert_user(u.id, u.username, u.first_name)
    await db.log(f"start: {u.id} @{u.username}")
    admin = await db.is_admin(u.id)
    await update.effective_message.reply_text(
        tx.WELCOME, parse_mode=ParseMode.MARKDOWN, reply_markup=kb.main_menu(admin)
    )


async def about(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    await q.edit_message_text(tx.ABOUT, parse_mode=ParseMode.MARKDOWN, reply_markup=kb.back())


async def me(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    uid = update.effective_user.id
    admin = await db.is_admin(uid)
    limit = await db.get_setting("daily_limit", "30")
    lines = [f"*👤 حسابك*\n\n🆔 `{uid}`", f"🛠️ مشرف: {'نعم' if admin else 'لا'}"]
    if not admin:
        for f in ("ig", "tt", "ph", "tg", "vr"):
            lines.append(f"• {f}: `{await db.used(uid, f)}/{limit}`")
    await q.edit_message_text("\n".join(lines), parse_mode=ParseMode.MARKDOWN, reply_markup=kb.back())


async def nav(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    target = q.data.split(":")[1]
    admin = await db.is_admin(update.effective_user.id)
    menus = {
        "main": (tx.WELCOME, kb.main_menu(admin)),
        "ig": ("*🔍 إنستغرام* — اختر:", kb.ig_menu()),
        "tt": ("*🎵 تيك توك* — اختر:", kb.tt_menu()),
        "ph": ("*📱 أرقام وواتساب* — اختر:", kb.ph_menu()),
        "tg": ("*✈️ تلغرام* — اختر:", kb.tg_menu()),
        "vr": ("*🦠 سكربتات جاهزة* — اختر:", kb.vr_menu()),
    }
    text, markup = menus.get(target, (tx.WELCOME, kb.main_menu(admin)))
    await q.edit_message_text(text, parse_mode=ParseMode.MARKDOWN, reply_markup=markup)


PROMPTS = {
    "ig:info": ("ig", "info", "أرسل اسم مستخدم إنستغرام بدون @:"),
    "ig:posts": ("ig", "posts", "أرسل اسم المستخدم لعرض منشوراته:"),
    "ig:dl": ("ig", "dl", "أرسل رابط المنشور أو الـ shortcode:"),
    "tt:info": ("tt", "info", "أرسل اسم مستخدم تيك توك بدون @:"),
    "tt:posts": ("tt", "posts", "أرسل اسم المستخدم لعرض فيديوهاته:"),
    "tt:dl": ("tt", "dl", "أرسل رابط فيديو تيك توك:"),
    "ph:check": ("ph", "check", "أرسل الرقم بالصيغة الدولية مثل +9665xxxxxxxx:"),
    "ph:wa": ("ph", "wa", "أرسل الرقم لفحص واتساب:"),
    "ph:user": ("ph", "user", "أرسل يوزر واتساب بدون @:"),
    "tg:info": ("tg", "info", "أرسل يوزر تلغرام بدون @:"),
    "tg:photo": ("tg", "photo", "أرسل يوزر تلغرام لجلب صورته:"),
}


async def ask(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    if q.data not in PROMPTS:
        return
    service, action, prompt = PROMPTS[q.data]
    if not await gate(update, ctx, service):
        return
    ctx.user_data["await"] = (service, action)
    await q.message.reply_text(prompt, reply_markup=ForceReply(selective=True))


async def on_text(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    state = ctx.user_data.get("await")
    if not state:
        admin = await db.is_admin(update.effective_user.id)
        await update.message.reply_text("استخدم الأزرار 👇", reply_markup=kb.main_menu(admin))
        return
    service, action = state
    value = update.message.text.strip()
    msg = await update.message.reply_text("⏳ جاري العمل...")
    try:
        if service == "ig":
            await ig_action(msg, action, value)
        elif service == "tt":
            await tt_action(msg, action, value)
        elif service == "ph":
            await ph_action(msg, action, value)
        elif service == "tg":
            await tg_action(msg, action, value)
        await charge(update.effective_user.id, service)
    except Exception as e:
        await msg.edit_text(f"⚠️ خطأ: `{html.escape(str(e))[:200]}`", parse_mode=ParseMode.MARKDOWN)
    ctx.user_data.pop("await", None)


async def ig_action(msg, action, value):
    if action == "dl":
        sc = value.rstrip("/").split("/")[-1].split("?")[0]
        link = await instagram.resolve_media(sc)
        if not link:
            await msg.edit_text("❌ تعذّر الاستخراج. تأكد أن المنشور عام.")
        elif ".mp4" in link:
            await msg.edit_text(f"🎬 [تحميل الفيديو]({link})", parse_mode=ParseMode.MARKDOWN)
        else:
            await msg.reply_photo(link, caption="🖼️ تم الاستخراج")
            await msg.delete()
        return

    user = await instagram.get_profile(value)
    if not user:
        await msg.edit_text("❌ الحساب غير موجود أو محظور مؤقتًا.")
        return
    s = instagram.stats(user)

    if action == "info":
        text = (
            f"*👤 {html.escape(s['full_name'] or s['username'] or '')}*\n"
            f"`@{html.escape(str(s['username']))}`\n\n"
            f"🆔 `{s['id']}`\n👥 متابعون: `{s['followers']}`\n➡️ يتابع: `{s['following']}`\n"
            f"🖼️ منشورات: `{s['posts']}`\n✅ موثّق: {'نعم' if s['verified'] else 'لا'}\n"
            f"🔒 خاص: {'نعم' if s['private'] else 'لا'}\n💼 تجاري: {'نعم' if s['business'] else 'لا'}\n"
            f"🏷️ {html.escape(s['category'] or '—')}\n🔗 {html.escape(s['external_url'] or '—')}\n\n"
            f"📝 {html.escape(s['bio'] or '—')}"
        )
        await msg.edit_text(text, parse_mode=ParseMode.MARKDOWN, disable_web_page_preview=True)
        if s["pic"]:
            await msg.reply_photo(s["pic"], caption=f"@{s['username']}")
        return

    posts = instagram.media(user, MAX_RESULTS)
    if not posts:
        await msg.edit_text("🔒 لا منشورات ظاهرة.")
        return
    await msg.edit_text(f"📊 المعروض: {len(posts)}")
    for p in posts[:5]:
        await msg.reply_photo(
            p["thumb"],
            caption=f"❤️ {p['likes']} · 💬 {p['comments']}\n{html.escape((p['caption'] or '')[:150])}\n"
                    f"https://instagram.com/p/{p['shortcode']}",
        )


async def tt_action(msg, action, value):
    if action == "dl":
        d = await tiktok.download(value)
        if not d or not d.get("video"):
            await msg.edit_text("❌ تعذّر التحميل.")
            return
        await msg.edit_text(f"🎬 [فيديو]({d['video']})\n🎵 [صوت]({d['music']})", parse_mode=ParseMode.MARKDOWN)
        return

    u = await tiktok.get_user(value)
    if not u:
        await msg.edit_text("❌ الحساب غير موجود.")
        return

    if action == "info":
        text = (
            f"*👤 {html.escape(u['nickname'] or u['unique_id'] or '')}*\n"
            f"`@{html.escape(str(u['unique_id']))}`\n\n"
            f"🆔 `{u['id']}`\n👥 متابعون: `{u['followers']}`\n➡️ يتابع: `{u['following']}`\n"
            f"❤️ إعجابات: `{u['likes']}`\n🎬 فيديوهات: `{u['videos']}`\n"
            f"✅ موثّق: {'نعم' if u['verified'] else 'لا'}\n🔒 خاص: {'نعم' if u['private'] else 'لا'}\n"
            f"🌍 {html.escape(u['region'] or '—')}\n\n📝 {html.escape(u['signature'] or '—')}"
        )
        await msg.edit_text(text, parse_mode=ParseMode.MARKDOWN, disable_web_page_preview=True)
        if u["avatar"]:
            await msg.reply_photo(u["avatar"], caption=f"@{u['unique_id']}")
        return

    posts = await tiktok.get_posts(value, MAX_RESULTS)
    if not posts:
        await msg.edit_text("📭 لا فيديوهات ظاهرة.")
        return
    await msg.edit_text(f"🎬 المعروض: {len(posts)}")
    for p in posts[:5]:
        await msg.reply_photo(
            p["cover"],
            caption=f"▶️ {p['play']} · ❤️ {p['likes']} · 💬 {p['comments']}\n"
                    f"{html.escape((p['desc'] or '')[:120])}\n{p['url']}",
        )


async def ph_action(msg, action, value):
    if action == "user":
        html_page = await telegram_lookup.tme_page(value)  # إعادة استخدام نفس الجلسة
        await msg.edit_text(
            f"🔗 https://wa.me/{value}\n{'✅ يبدو صالحًا' if html_page is not None else '⚠️ غير مؤكد'}",
            disable_web_page_preview=True,
        )
        return

    r = phone.analyze(value)
    if not r:
        await msg.edit_text("❌ رقم غير صالح. استخدم صيغة دولية مثل +9665xxxxxxxx")
        return

    if action == "check":
        await msg.edit_text(
            f"*📱 تحليل الرقم*\n\n`{r['e164']}`\n📄 `{r['intl']}`\n"
            f"✅ صالح: {'نعم' if r['valid'] else 'لا'}\n🌍 الدولة: {html.escape(r['region'] or '—')}\n"
            f"📡 الشبكة: {html.escape(r['carrier'] or '—')}\n🕐 التوقيت: {html.escape(r['tz'] or '—')}\n"
            f"🔤 النوع: {r['type']}",
            parse_mode=ParseMode.MARKDOWN,
        )
        return

    exists = await phone.whatsapp_exists(r["e164"])
    if exists is None:
        await msg.edit_text("⚠️ تعذّر الفحص.")
        return
    await msg.edit_text(
        f"💬 `{r['e164']}`\n\n{'✅ مسجّل على واتساب' if exists else '❌ لا يبدو مسجّلًا'}\n"
        f"https://wa.me/{r['e164'].lstrip('+')}",
        parse_mode=ParseMode.MARKDOWN, disable_web_page_preview=True,
    )


async def tg_action(msg, action, value):
    chat = await telegram_lookup.get_chat(BOT_TOKEN, value)
    if not chat:
        await msg.edit_text("❌ لم يُعثر على الحساب.")
        return
    if action == "info":
        extra = await telegram_lookup.tme_page(value)
        text = (
            f"*✈️ معلومات*\n\n👤 {html.escape(chat['title'] or '—')}\n🆔 `{chat['id']}`\n"
            f"🏷️ {chat['type']}\n🔗 @{html.escape(str(chat['username'] or value))}\n"
            f"🔒 إخفاء التمرير: {'نعم' if chat['private_forwards'] else 'لا'}\n"
            f"📝 {html.escape(chat['bio'] or '—')}"
        )
        if extra and extra.get("extra"):
            text += f"\n\n👥 {html.escape(extra['extra'])}"
        await msg.edit_text(text, parse_mode=ParseMode.MARKDOWN, disable_web_page_preview=True)
        return
    try:
        photos = await msg.get_bot().get_user_profile_photos(chat["id"], limit=1)
        if photos.total_count == 0:
            await msg.edit_text("🖼️ لا صورة.")
            return
        f = await photos.photos[0][-1].get_file()
        await msg.reply_photo(f.file_id, caption=f"@{chat['username'] or value}")
        await msg.delete()
    except Exception:
        await msg.edit_text("🖼️ لا صورة متاحة.")
