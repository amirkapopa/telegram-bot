import aiohttp
import json

from config import BOT_TOKEN


async def gift_premium_subscription(user_id: int, month_count: int, star_count: int, text: str) -> tuple[bool, dict]:
    """
    Premium gifting placeholder.

    CHANGE HERE:
    If you want real automatic gifting, keep this function and connect it
    to the exact Telegram Bot API call you plan to use.

    For now it already shows the correct structure for a raw Bot API request.
    """
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/giftPremiumSubscription"

    payload = {
        "user_id": user_id,
        "month_count": month_count,
        "star_count": star_count,
        "text": text,
    }

    try:
        async with aiohttp.ClientSession() as session:
            async with session.post(url, json=payload, timeout=30) as response:
                data = await response.json()
                return bool(data.get("ok")), data
    except Exception as e:
        return False, {"ok": False, "error": str(e)}


def apply_discount(amount_xtr: int, discount_percent: int) -> int:
    discounted = amount_xtr - (amount_xtr * discount_percent // 100)
    return max(discounted, 1)


def build_start_link(bot_username: str, referral_user_id: int) -> str:
    return f"https://t.me/{bot_username}?start=ref_{referral_user_id}"
