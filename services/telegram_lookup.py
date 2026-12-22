from utils.http import fetch_json, fetch_text

API = "https://api.telegram.org/bot{token}/{method}"


async def get_chat(token: str, username: str):
    u = username.strip().lstrip("@")
    data = await fetch_json(API.format(token=token, method="getChat") + f"?chat_id=@{u}")
    if not data or not data.get("ok"):
        return None
    c = data["result"]
    return {
        "id": c.get("id"),
        "type": c.get("type"),
        "title": c.get("title") or " ".join(filter(None, [c.get("first_name"), c.get("last_name")])),
        "username": c.get("username"),
        "bio": c.get("bio"),
        "private_forwards": c.get("has_private_forwards"),
    }


async def tme_page(username: str):
    html = await fetch_text(f"https://t.me/{username.strip().lstrip('@')}")
    if not html:
        return None
    out = {}
    if 'tgme_page_extra">' in html:
        out["extra"] = html.split('tgme_page_extra">', 1)[1].split("<", 1)[0].strip()
    return out or None
