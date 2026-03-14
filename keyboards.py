from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton


def main_menu():
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="⭐ Telegram Premium",
                                  callback_data="menu:premium")],
            [InlineKeyboardButton(text="🎮 Games", callback_data="menu:games")],
            [
                InlineKeyboardButton(text="📦 My Orders",
                                     callback_data="menu:orders"),
                InlineKeyboardButton(
                    text="👤 Profile", callback_data="menu:profile"),
            ],
            [
                InlineKeyboardButton(
                    text="🎁 Referral", callback_data="menu:referral"),
                InlineKeyboardButton(text="🏷 Promo Code",
                                     callback_data="menu:promo"),
            ],
            [
                InlineKeyboardButton(
                    text="🆘 Support", callback_data="menu:support"),
                InlineKeyboardButton(
                    text="📝 Review", callback_data="menu:review"),
            ],
        ]
    )


def back_menu():
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="⬅ Back", callback_data="menu:home")]
        ]
    )


def premium_menu():
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="⭐ Buy for myself",
                                  callback_data="premium:self")],
            [InlineKeyboardButton(
                text="🎁 Gift to another user ID", callback_data="premium:gift")],
            [InlineKeyboardButton(text="⬅ Back", callback_data="menu:home")],
        ]
    )


def premium_plan_menu():
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="3 months — 1000 XTR",
                                  callback_data="buy:premium_3m")],
            [InlineKeyboardButton(text="6 months — 1500 XTR",
                                  callback_data="buy:premium_6m")],
            [InlineKeyboardButton(
                text="12 months — 2500 XTR", callback_data="buy:premium_12m")],
            [InlineKeyboardButton(
                text="⬅ Back", callback_data="menu:premium")],
        ]
    )


def games_menu():
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="PUBG Mobile — 60 UC",
                                  callback_data="draft:pubg_60uc")],
            [InlineKeyboardButton(text="Roblox — 400 Robux",
                                  callback_data="draft:roblox_400")],
            [InlineKeyboardButton(
                text="Standoff 2 — Gold Pack", callback_data="draft:standoff_small")],
            [InlineKeyboardButton(text="⬅ Back", callback_data="menu:home")],
        ]
    )
