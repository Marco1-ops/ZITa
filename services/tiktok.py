import json
import re

from utils.http import fetch_json, fetch_text

TIKWM = "https://api.tikwm.com/api"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"


def clean(u: str) -> str:
    return u.strip().lstrip("@").split("?")[0].split("/")[-1]


def _dig(obj, key):
    if isinstance(obj, dict):
        if key in obj:
            return obj[key]
        for v in obj.values():
            r = _dig(v, key)
            if r is not None:
                return r
    elif isinstance(obj, list):
        for v in obj:
            r = _dig(v, key)
            if r is not None:
                return r
    return None


async def get_user(username: str):
    u = clean(username)
    data = await fetch_json(f"{TIKWM}/user/info?unique_id={u}")
    if data and data.get("data"):
        d = data["data"]
        st = d.get("stats") or {}
        return {
            "id": d.get("id"), "unique_id": d.get("uniqueId"), "nickname": d.get("nickname"),
            "signature": d.get("signature"), "verified": d.get("verified"),
            "private": d.get("privateAccount"), "region": d.get("region"),
            "avatar": d.get("avatarLarger"), "followers": st.get("followerCount"),
            "following": st.get("followingCount"), "likes": st.get("heartCount"),
            "videos": st.get("videoCount"),
        }
    html = await fetch_text(f"https://www.tiktok.com/@{u}", headers={"User-Agent": UA})
    if not html:
        return None
    m = re.search(r'id="__UNIVERSAL_DATA_FOR_REHYDRATION__"[^>]*>(.*?)</script>', html, re.S)
    if not m:
        return None
    try:
        payload = json.loads(m.group(1))
    except Exception:
        return None
    info = _dig(payload, "userInfo") or {}
    user, st = info.get("user") or {}, info.get("stats") or {}
    if not user:
        return None
    return {
        "id": user.get("id"), "unique_id": user.get("uniqueId"), "nickname": user.get("nickname"),
        "signature": user.get("signature"), "verified": user.get("verified"),
        "private": user.get("privateAccount"), "region": user.get("region"),
        "avatar": user.get("avatarLarger"), "followers": st.get("followerCount"),
        "following": st.get("followingCount"), "likes": st.get("heartCount"),
        "videos": st.get("videoCount"),
    }


async def get_posts(username: str, count: int = 6):
    u = clean(username)
    data = await fetch_json(f"{TIKWM}/user/posts?unique_id={u}&count={count}")
    if not data or not data.get("data"):
        return []
    out = []
    for v in (data["data"].get("videos") or [])[:count]:
        out.append({
            "desc": v.get("title"), "play": v.get("play_count"), "likes": v.get("digg_count"),
            "comments": v.get("comment_count"), "cover": v.get("cover"),
            "url": f"https://www.tiktok.com/@{u}/video/{v.get('video_id')}",
        })
    return out


async def download(url: str):
    data = await fetch_json(f"{TIKWM}/?url={url}&hd=1")
    if not data or not data.get("data"):
        return None
    d = data["data"]
    return {
        "video": d.get("hdplay") or d.get("play"),
        "music": (d.get("music_info") or {}).get("play"),
    }
