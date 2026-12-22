from telegram import InlineKeyboardButton as B, InlineKeyboardMarkup as M

from services.virus_gen import SCRIPTS


def main_menu(is_admin=False) -> M:
    rows = [
        [B("🔍 إنستغرام", callback_data="ig:menu"), B("🎵 تيك توك", callback_data="tt:menu")],
        [B("📱 رقم / واتساب", callback_data="ph:menu"), B("✈️ تلغرام", callback_data="tg:menu")],
        [B("🦠 سكربتات", callback_data="vr:menu"), B("👤 حسابي", callback_data="me")],
        [B("ℹ️ عن البوت", callback_data="info")],
    ]
    if is_admin:
        rows.append([B("🛠️ لوحة التحكم", callback_data="ad:panel")])
    return M(rows)


def back(target="main") -> M:
    return M([[B("↩️ رجوع", callback_data=f"nav:{target}")]])


def ig_menu() -> M:
    return M([
        [B("👤 معلومات الحساب", callback_data="ig:info")],
        [B("🖼️ آخر المنشورات", callback_data="ig:posts")],
        [B("📥 تحميل منشور", callback_data="ig:dl")],
        [B("↩️ رجوع", callback_data="nav:main")],
    ])


def tt_menu() -> M:
    return M([
        [B("👤 معلومات الحساب", callback_data="tt:info")],
        [B("🎬 آخر الفيديوهات", callback_data="tt:posts")],
        [B("📥 تحميل فيديو", callback_data="tt:dl")],
        [B("↩️ رجوع", callback_data="nav:main")],
    ])


def ph_menu() -> M:
    return M([
        [B("🔎 فحص رقم", callback_data="ph:check")],
        [B("💬 فحص واتساب", callback_data="ph:wa")],
        [B("🔗 يوزر واتساب", callback_data="ph:user")],
        [B("↩️ رجوع", callback_data="nav:main")],
    ])


def tg_menu() -> M:
    return M([
        [B("👁️ معلومات يوزر", callback_data="tg:info")],
        [B("🖼️ صورة الحساب", callback_data="tg:photo")],
        [B("↩️ رجوع", callback_data="nav:main")],
    ])


def vr_menu() -> M:
    rows, row = [], []
    for key, (label, _, _) in SCRIPTS.items():
        row.append(B(label, callback_data=f"vr:get:{key}"))
        if len(row) == 2:
            rows.append(row); row = []
    if row:
        rows.append(row)
    rows.append([B("↩️ رجوع", callback_data="nav:main")])
    return M(rows)


# ---------- admin ----------
def admin_panel() -> M:
    return M([
        [B("📊 الإحصائيات", callback_data="ad:stats")],
        [B("📢 إذاعة", callback_data="ad:bc"), B("🪵 السجل", callback_data="ad:logs")],
        [B("👥 المستخدمون", callback_data="ad:users")],
        [B("➕ إضافة مشرف", callback_data="ad:addadmin"), B("🧑‍⚖️ المشرفون", callback_data="ad:admins")],
        [B("🎛️ الأدوات", callback_data="ad:feat"), B("⚙️ الإعدادات", callback_data="ad:cfg")],
        [B("↩️ رجوع", callback_data="nav:main")],
    ])


def features_kb(states: dict) -> M:
    labels = {"ig": "إنستغرام", "tt": "تيك توك", "ph": "الأرقام", "tg": "تلغرام", "vr": "السكربتات"}
    rows = []
    for key, label in labels.items():
        on = states.get(key) == "1"
        rows.append([B(f"{'🟢' if on else '🔴'} {label}", callback_data=f"ad:ftoggle:{key}")])
    rows.append([B("↩️ رجوع", callback_data="ad:panel")])
    return M(rows)


def settings_kb(maintenance: bool) -> M:
    return M([
        [B("🔢 تغيير الحد اليومي", callback_data="ad:setlimit")],
        [B("🛠️ إيقاف/تشغيل الصيانة" if maintenance else "🛠️ تشغيل وضع الصيانة", callback_data="ad:maint")],
        [B("↩️ رجوع", callback_data="ad:panel")],
    ])


def confirm_kb(action: str) -> M:
    return M([
        [B("✅ تأكيد", callback_data=f"ad:yes:{action}"), B("❌ إلغاء", callback_data="ad:panel")],
    ])


def user_row(uid: int, banned: bool) -> M:
    return M([
        [B("🚫 حظر" if not banned else "♻️ رفع الحظر", callback_data=f"ad:ban:{uid}")],
        [B("➕ مشرف" if not banned else "➕ مشرف", callback_data=f"ad:mk:{uid}")],
        [B("↩️ رجوع", callback_data="ad:users")],
    ])
