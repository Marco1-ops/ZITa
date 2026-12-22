import re

from config import IG_APP_ID, IG_SESSIONID
from utils.http import fetch_json, fetch_text

HEADERS = {
    "x-ig-app-id": IG_APP_ID,
    "Accept": "*/*",
    "Accept-Language": "en-US,en;q=0.9",
    "User-Agent": (
        "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 "
        "(KHTML, like Gecko) Mobile/15E148 Instagram 302.0.0.0.0 (iPhone14,5; U; iOS 17_0; en_US)"
    ),
}
COOKIES = {"sessionid": IG_SESSIONID} if IG_SESSIONID else {}


def clean(u: str) -> str:
    return u.strip().lstrip("@").rstrip("/").split("/")[-1].split("?")[0]


async def get_profile(username: str):
    u = clean(username)
    for url in (
        f"https://i.instagram.com/api/v1/users/web_profile_info/?username={u}",
        f"https://www.instagram.com/api/v1/users/web_profile_info/?username={u}",
    ):
        data = await fetch_json(url, headers=HEADERS, cookies=COOKIES)
        if isinstance(data, dict):
            user = (data.get("data") or {}).get("user")
            if user:
                return user
    data = await fetch_json(f"https://www.instagram.com/{u}/?__a=1&__d=dis",
                            headers={"User-Agent": HEADERS["User-Agent"]}, cookies=COOKIES)
    if data:
        return (data.get("graphql") or {}).get("user") or data.get("user")
    return None


def stats(user: dict) -> dict:
    return {
        "id": user.get("id") or user.get("pk"),
        "username": user.get("username"),
        "full_name": user.get("full_name"),
        "bio": user.get("biography"),
        "followers": (user.get("edge_followed_by") or {}).get("count"),
        "following": (user.get("edge_follow") or {}).get("count"),
        "posts": (user.get("edge_owner_to_timeline_media") or {}).get("count"),
        "verified": user.get("is_verified"),
        "private": user.get("is_private"),
        "business": user.get("is_business_account"),
        "category": user.get("category_name"),
        "external_url": user.get("external_url"),
        "pic": user.get("profile_pic_url_hd") or user.get("profile_pic_url"),
    }


def media(user: dict, limit: int = 6) -> list[dict]:
    edges = (user.get("edge_owner_to_timeline_media") or {}).get("edges") or []
    out = []
    for e in edges[:limit]:
        n = e.get("node") or {}
        caps = (n.get("edge_media_to_caption") or {}).get("edges") or [{}]
        out.append({
            "shortcode": n.get("shortcode"),
            "caption": (caps[0].get("node") or {}).get("text", ""),
            "likes": (n.get("edge_liked_by") or n.get("edge_media_preview_like") or {}).get("count"),
            "comments": (n.get("edge_media_to_comment") or {}).get("count"),
            "thumb": n.get("display_url") or n.get("thumbnail_src"),
            "video": n.get("video_url"),
        })
    return out


async def resolve_media(shortcode: str):
    data = await fetch_json(f"https://www.instagram.com/p/{shortcode}/?__a=1&__d=dis",
                            headers={"User-Agent": HEADERS["User-Agent"]}, cookies=COOKIES)
    if data and data.get("items"):
        it = data["items"][0]
        if it.get("video_versions"):
            return it["video_versions"][0]["url"]
        if it.get("image_versions2"):
            return it["image_versions2"]["candidates"][0]["url"]
    html = await fetch_text(f"https://www.instagram.com/p/{shortcode}/embed/captioned/",
                            headers={"User-Agent": HEADERS["User-Agent"]})
    if html:
        links = re.findall(r'https://[^"]+\.(?:jpg|mp4)[^"]*', html)
        if links:
            return links[0]
    return None
