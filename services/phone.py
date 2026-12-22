import phonenumbers
from phonenumbers import carrier, geocoder, timezone

from utils.http import fetch_text

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"


def analyze(raw: str):
    raw = raw.strip().replace(" ", "").replace("-", "")
    if raw.startswith("00"):
        raw = "+" + raw[2:]
    elif raw.startswith("0") and not raw.startswith("+"):
        raw = "+" + raw
    try:
        num = phonenumbers.parse(raw, None)
    except Exception:
        return None
    if not phonenumbers.is_possible_number(num):
        return None
    return {
        "e164": phonenumbers.format_number(num, phonenumbers.PhoneNumberFormat.E164),
        "intl": phonenumbers.format_number(num, phonenumbers.PhoneNumberFormat.INTERNATIONAL),
        "valid": phonenumbers.is_valid_number(num),
        "region": geocoder.description_for_number(num, "ar") or geocoder.description_for_number(num, "en"),
        "carrier": carrier.name_for_number(num, "en"),
        "tz": ", ".join(timezone.time_zones_for_number(num)),
        "type": str(phonenumbers.number_type(num)).replace("PhoneNumberType.", ""),
    }


async def whatsapp_exists(e164: str):
    html = await fetch_text(f"https://wa.me/{e164.lstrip('+')}", headers={"User-Agent": UA})
    if html is None:
        return None
    return "invalid" not in html.lower()
