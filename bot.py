import asyncio
import json
import logging
import uuid

from aiogram import Bot, Dispatcher, F
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.filters import Command, CommandStart
from aiogram.types import Message, CallbackQuery, LabeledPrice, PreCheckoutQuery

from config import BOT_TOKEN, ADMIN_ID, ADMIN_USERNAME, BOT_USERNAME
from keyboards import main_menu, back_menu, premium_menu, premium_plan_menu, games_menu
from database import (
    init_db,
    register_user,
    update_user_info,
    get_user,
    get_all_user_ids,
    add_referral_bonus,
    save_order,
    get_order,
    get_user_orders,
    get_last_orders,
    mark_paid,
    mark_done,
    mark_failed,
    save_review,
    create_promo_code,
    get_promo_code,
    has_user_used_promo,
    apply_promo_usage,
    get_stats,
)
from services import gift_premium_subscription, apply_discount, build_start_link

logging.basicConfig(level=logging.INFO)

bot = Bot(
    token=BOT_TOKEN,
    default=DefaultBotProperties(parse_mode=ParseMode.HTML),
)
dp = Dispatcher()

# Temporary user states
# CHANGE HERE:
# If later you want stronger reliability after restarts, move these states into DB or Redis.
user_state: dict[int, dict] = {}


class Product:
    def __init__(self, sku: str, title: str, description: str, amount_xtr: int, category: str, metadata: dict):
        self.sku = sku
        self.title = title
        self.description = description
        self.amount_xtr = amount_xtr
        self.category = category
        self.metadata = metadata


CATALOG = {
    "premium_3m": Product(
        "premium_3m",
        "Telegram Premium — 3 months",
        "Telegram Premium gift for 3 months",
        1000,
        "premium",
        {"month_count": 3, "star_count": 1000},
    ),
    "premium_6m": Product(
        "premium_6m",
        "Telegram Premium — 6 months",
        "Telegram Premium gift for 6 months",
        1500,
        "premium",
        {"month_count": 6, "star_count": 1500},
    ),
    "premium_12m": Product(
        "premium_12m",
        "Telegram Premium — 12 months",
        "Telegram Premium gift for 12 months",
        2500,
        "premium",
        {"month_count": 12, "star_count": 2500},
    ),
    "pubg_60uc": Product(
        "pubg_60uc",
        "PUBG Mobile — 60 UC",
        "PUBG Mobile top-up",
        250,
        "game",
        {"game": "PUBG Mobile", "package": "60 UC"},
    ),
    "roblox_400": Product(
        "roblox_400",
        "Roblox — 400 Robux",
        "Roblox top-up",
        350,
        "game",
        {"game": "Roblox", "package": "400 Robux"},
    ),
    "standoff_small": Product(
        "standoff_small",
        "Standoff 2 — Gold Pack",
        "Standoff 2 top-up",
        300,
        "game",
        {"game": "Standoff 2", "package": "Gold Pack"},
    ),
}


async def safe_register_user(message: Message, start_arg: str | None = None):
    referred_by = None

    # Referral support: /start ref_123456
    if start_arg and start_arg.startswith("ref_"):
        try:
            possible_ref = int(start_arg.split("_", 1)[1])
            if possible_ref != message.from_user.id:
                referred_by = possible_ref
        except ValueError:
            referred_by = None

    await register_user(
        user_id=message.from_user.id,
        username=message.from_user.username,
        full_name=message.from_user.full_name,
        referred_by=referred_by,
    )
    await update_user_info(
        user_id=message.from_user.id,
        username=message.from_user.username,
        full_name=message.from_user.full_name,
    )


@dp.message(CommandStart(deep_link=True))
async def start_with_arg_handler(message: Message, command: CommandStart):
    await safe_register_user(message, command.args)
    await message.answer(
        "<b>Welcome to the shop bot</b>\n\n"
        "Buy Telegram Premium and game top-ups.\n"
        "Use the menu below.",
        reply_markup=main_menu(),
    )


@dp.message(CommandStart())
async def start_handler(message: Message):
    await safe_register_user(message)
    await message.answer(
        "<b>Welcome to the shop bot</b>\n\n"
        "Buy Telegram Premium and game top-ups.\n"
        "Use the menu below.",
        reply_markup=main_menu(),
    )


@dp.callback_query(F.data.startswith("menu:"))
async def menu_handler(callback: CallbackQuery):
    action = callback.data.split(":")[1]
    user = await get_user(callback.from_user.id)

    if action == "home":
        await callback.message.edit_text(
            "<b>Main Menu</b>\nChoose an option:",
            reply_markup=main_menu(),
        )

    elif action == "premium":
        await callback.message.edit_text(
            "<b>Telegram Premium</b>\nChoose how you want to buy:",
            reply_markup=premium_menu(),
        )

    elif action == "games":
        await callback.message.edit_text(
            "<b>Games</b>\nChoose a package:",
            reply_markup=games_menu(),
        )

    elif action == "profile":
        text = (
            "<b>Your Profile</b>\n\n"
            f"ID: <code>{callback.from_user.id}</code>\n"
            f"Username: @{callback.from_user.username or 'no_username'}\n"
            f"Name: {callback.from_user.full_name}\n"
            f"Referral balance: <b>{user['referral_balance'] if user else 0}</b>"
        )
        await callback.message.edit_text(text, reply_markup=back_menu())

    elif action == "orders":
        orders = await get_user_orders(callback.from_user.id)
        if not orders:
            text = "<b>My Orders</b>\n\nNo orders yet."
        else:
            lines = ["<b>My Orders</b>\n"]
            for order in orders:
                lines.append(
                    f"• <code>{order['id'][:8]}</code> | {order['sku']} | {order['status']} | {order['amount_xtr']} XTR"
                )
            text = "\n".join(lines)
        await callback.message.edit_text(text, reply_markup=back_menu())

    elif action == "referral":
        ref_link = build_start_link(BOT_USERNAME, callback.from_user.id)
        text = (
            "<b>Referral Program</b>\n\n"
            "Invite friends with your personal link.\n"
            "When they buy, you can reward them or track them.\n\n"
            f"Your link:\n<code>{ref_link}</code>\n\n"
            f"Your balance: <b>{user['referral_balance'] if user else 0}</b>"
        )
        await callback.message.edit_text(text, reply_markup=back_menu())

    elif action == "promo":
        user_state[callback.from_user.id] = {"mode": "promo_input"}
        await callback.message.edit_text(
            "<b>Promo Code</b>\n\nSend your promo code in the next message.",
            reply_markup=back_menu(),
        )

    elif action == "support":
        user_state[callback.from_user.id] = {"mode": "support"}
        admin_text = f"@{ADMIN_USERNAME}" if ADMIN_USERNAME else "admin"
        await callback.message.edit_text(
            "<b>Support</b>\n\n"
            "Send your issue in the next message.\n"
            "You can send text, screenshot, photo, video, or screen recording.\n\n"
            f"For urgent issues, contact {admin_text}.",
            reply_markup=back_menu(),
        )

    elif action == "review":
        user_state[callback.from_user.id] = {"mode": "review"}
        await callback.message.edit_text(
            "<b>Leave a review</b>\n\nSend your отзыв in the next message.",
            reply_markup=back_menu(),
        )

    await callback.answer()


@dp.callback_query(F.data.startswith("premium:"))
async def premium_mode_handler(callback: CallbackQuery):
    mode = callback.data.split(":")[1]

    if mode == "self":
        user_state[callback.from_user.id] = {"mode": "premium_self"}
        await callback.message.edit_text(
            "<b>Premium for yourself</b>\nNow choose a plan:",
            reply_markup=premium_plan_menu(),
        )

    elif mode == "gift":
        user_state[callback.from_user.id] = {
            "mode": "premium_gift_wait_user_id"}
        await callback.message.edit_text(
            "<b>Gift Premium</b>\n\n"
            "Send the target Telegram user ID in the next message.\n\n"
            "Example:\n<code>123456789</code>",
            reply_markup=back_menu(),
        )

    await callback.answer()


@dp.callback_query(F.data.startswith("draft:"))
async def game_draft_handler(callback: CallbackQuery):
    sku = callback.data.split(":")[1]
    product = CATALOG.get(sku)

    if not product:
        await callback.answer("Product not found", show_alert=True)
        return

    user_state[callback.from_user.id] = {"mode": "game_id", "sku": sku}
    await callback.message.answer(
        f"<b>{product.title}</b>\n\n"
        f"Send your <b>{product.metadata['game']}</b> player ID or username.\n"
        f"Package: <b>{product.metadata['package']}</b>"
    )
    await callback.answer()


@dp.callback_query(F.data.startswith("buy:"))
async def buy_handler(callback: CallbackQuery):
    sku = callback.data.split(":")[1]
    product = CATALOG.get(sku)

    if not product:
        await callback.answer("Product not found", show_alert=True)
        return

    state = user_state.get(callback.from_user.id, {})
    mode = state.get("mode")

    target_user_id = callback.from_user.id
    order_kind = "premium_self"

    if mode == "premium_gift_ready":
        target_user_id = state["target_user_id"]
        order_kind = "premium_gift"

    # Promo code discount support
    promo_code = state.get("promo_code")
    final_amount = product.amount_xtr
    discount_percent = 0

    if promo_code:
        promo = await get_promo_code(promo_code)
        if promo and promo["is_active"] == 1 and promo["used_count"] < promo["max_uses"]:
            discount_percent = promo["discount_percent"]
            final_amount = apply_discount(product.amount_xtr, discount_percent)

    order_id = str(uuid.uuid4())

    payload = {
        "order_id": order_id,
        "sku": sku,
        "kind": order_kind,
    }

    extra_data = {
        "target_user_id": target_user_id,
        "promo_code": promo_code,
        "discount_percent": discount_percent,
    }

    await save_order(
        order_id=order_id,
        user_id=callback.from_user.id,
        username=callback.from_user.username,
        sku=sku,
        category=product.category,
        amount_xtr=final_amount,
        payload=payload,
        extra_data=extra_data,
    )

    description = product.description
    if target_user_id != callback.from_user.id:
        description += f"\nGift for user ID: {target_user_id}"
    if discount_percent:
        description += f"\nPromo applied: -{discount_percent}%"

    await bot.send_invoice(
        chat_id=callback.message.chat.id,
        title=product.title,
        description=description,
        payload=json.dumps(payload, ensure_ascii=False),
        provider_token="",   # Stars payment
        currency="XTR",
        prices=[LabeledPrice(label=product.title, amount=final_amount)],
        start_parameter=f"order_{sku}",
    )

    await callback.answer()


@dp.pre_checkout_query()
async def pre_checkout_handler(pre_checkout_query: PreCheckoutQuery):
    try:
        payload = json.loads(pre_checkout_query.invoice_payload)
        order_id = payload.get("order_id")
        order = await get_order(order_id)

        if not order:
            await bot.answer_pre_checkout_query(
                pre_checkout_query.id,
                ok=False,
                error_message="Order not found",
            )
            return

        await bot.answer_pre_checkout_query(pre_checkout_query.id, ok=True)
    except Exception:
        await bot.answer_pre_checkout_query(
            pre_checkout_query.id,
            ok=False,
            error_message="Payment error",
        )


@dp.message(F.successful_payment)
async def successful_payment_handler(message: Message):
    sp = message.successful_payment
    payload = json.loads(sp.invoice_payload)
    order_id = payload["order_id"]

    order = await get_order(order_id)
    if not order:
        await message.answer("Payment received, but order was not found.")
        return

    await mark_paid(order_id, sp.telegram_payment_charge_id)

    sku = order["sku"]
    product = CATALOG[sku]
    extra_data = json.loads(order["extra_data"] or "{}")

    # Promo usage
    promo_code = extra_data.get("promo_code")
    if promo_code:
        already_used = await has_user_used_promo(order["user_id"], promo_code)
        if not already_used:
            await apply_promo_usage(order["user_id"], promo_code)

    # Referral bonus
    buyer = await get_user(order["user_id"])
    if buyer and buyer["referred_by"]:
        # CHANGE HERE:
        # This is how much bonus the inviter gets after a paid order.
        # Example: 20 means +20 referral balance.
        await add_referral_bonus(buyer["referred_by"], 20)

    if order["category"] == "premium":
        target_user_id = int(extra_data.get(
            "target_user_id", message.from_user.id))

        ok, result = await gift_premium_subscription(
            user_id=target_user_id,
            month_count=product.metadata["month_count"],
            star_count=product.metadata["star_count"],
            text="Thank you for your purchase. Your Telegram Premium gift has been sent.",
        )

        if ok:
            await mark_done(order_id)
            await message.answer(
                "✅ Payment successful.\n"
                "Premium was sent successfully."
            )

            # Optional notify recipient when gifted by another user
            if target_user_id != message.from_user.id:
                try:
                    await bot.send_message(
                        target_user_id,
                        "🎁 You received Telegram Premium as a gift."
                    )
                except Exception:
                    pass
        else:
            await mark_failed(order_id)
            await message.answer(
                "⚠ Payment was received, but Premium gifting failed.\n"
                "Admin has been notified."
            )
            await bot.send_message(
                ADMIN_ID,
                "<b>Premium gift failed</b>\n\n"
                f"Order ID: <code>{order_id}</code>\n"
                f"Buyer ID: <code>{message.from_user.id}</code>\n"
                f"Target ID: <code>{target_user_id}</code>\n"
                f"API response:\n<code>{json.dumps(result, ensure_ascii=False)}</code>"
            )
        return

    if order["category"] == "game":
        await bot.send_message(
            ADMIN_ID,
            "<b>New paid game order</b>\n\n"
            f"Order ID: <code>{order_id}</code>\n"
            f"User ID: <code>{message.from_user.id}</code>\n"
            f"Username: @{message.from_user.username or 'no_username'}\n"
            f"SKU: <b>{order['sku']}</b>\n"
            f"Charge ID: <code>{sp.telegram_payment_charge_id}</code>\n"
            f"Extra:\n<code>{order['extra_data']}</code>"
        )
        await message.answer("✅ Payment received. Your order was sent to admin.")


@dp.message(Command("orders"))
async def admin_orders_handler(message: Message):
    if message.from_user.id != ADMIN_ID:
        return

    orders = await get_last_orders()
    if not orders:
        await message.answer("No orders found.")
        return

    lines = ["<b>Last orders</b>\n"]
    for order in orders:
        lines.append(
            f"• <code>{order['id'][:8]}</code> | user <code>{order['user_id']}</code> | "
            f"{order['sku']} | {order['status']} | {order['amount_xtr']} XTR"
        )
    await message.answer("\n".join(lines))


@dp.message(Command("stats"))
async def admin_stats_handler(message: Message):
    if message.from_user.id != ADMIN_ID:
        return

    stats = await get_stats()
    await message.answer(
        "<b>Shop stats</b>\n\n"
        f"Users: <b>{stats['total_users']}</b>\n"
        f"Orders: <b>{stats['total_orders']}</b>\n"
        f"Completed: <b>{stats['done_orders']}</b>\n"
        f"Reviews: <b>{stats['total_reviews']}</b>\n"
        f"Revenue: <b>{stats['total_revenue']} XTR</b>"
    )


@dp.message(Command("done"))
async def admin_done_handler(message: Message):
    if message.from_user.id != ADMIN_ID:
        return

    parts = message.text.split(maxsplit=1)
    if len(parts) < 2:
        await message.answer("Usage: /done ORDER_ID")
        return

    order_id = parts[1].strip()
    order = await get_order(order_id)
    if not order:
        await message.answer("Order not found.")
        return

    await mark_done(order_id)
    await message.answer(f"Order <code>{order_id}</code> marked as done.")
    await bot.send_message(order["user_id"], f"✅ Your order <code>{order_id}</code> is completed.")


@dp.message(Command("reply"))
async def admin_reply_handler(message: Message):
    if message.from_user.id != ADMIN_ID:
        return

    parts = message.text.split(maxsplit=2)
    if len(parts) < 3:
        await message.answer("Usage: /reply USER_ID message")
        return

    user_id = int(parts[1])
    text = parts[2]

    try:
        await bot.send_message(user_id, f"💬 <b>Reply from support</b>\n\n{text}")
        await message.answer("Reply sent.")
    except Exception as e:
        await message.answer(f"Failed to send reply: {e}")


@dp.message(Command("broadcast"))
async def admin_broadcast_handler(message: Message):
    if message.from_user.id != ADMIN_ID:
        return

    parts = message.text.split(maxsplit=1)
    if len(parts) < 2:
        await message.answer("Usage: /broadcast your message here")
        return

    text = parts[1]
    user_ids = await get_all_user_ids()

    sent = 0
    failed = 0

    for user_id in user_ids:
        try:
            await bot.send_message(user_id, f"📢 <b>Announcement</b>\n\n{text}")
            sent += 1
        except Exception:
            failed += 1

    await message.answer(
        f"Broadcast finished.\nSent: {sent}\nFailed: {failed}"
    )


@dp.message(Command("createpromo"))
async def admin_create_promo_handler(message: Message):
    if message.from_user.id != ADMIN_ID:
        return

    parts = message.text.split()
    if len(parts) != 4:
        await message.answer("Usage: /createpromo CODE DISCOUNT_PERCENT MAX_USES")
        return

    code = parts[1].upper()
    discount_percent = int(parts[2])
    max_uses = int(parts[3])

    # CHANGE HERE:
    # You can add stronger validation if you want.
    if discount_percent < 1 or discount_percent > 90:
        await message.answer("Discount percent must be between 1 and 90.")
        return

    await create_promo_code(code, discount_percent, max_uses)
    await message.answer(
        f"Promo created:\nCode: <code>{code}</code>\nDiscount: {discount_percent}%\nMax uses: {max_uses}"
    )


@dp.message(F.text)
async def text_handler(message: Message):
    await safe_register_user(message)

    state = user_state.get(message.from_user.id)
    if not state:
        return

    mode = state.get("mode")

    if mode == "promo_input":
        promo_code = message.text.strip().upper()
        promo = await get_promo_code(promo_code)

        if not promo:
            await message.answer("❌ Promo code not found.", reply_markup=back_menu())
            user_state.pop(message.from_user.id, None)
            return

        if promo["is_active"] != 1:
            await message.answer("❌ Promo code is inactive.", reply_markup=back_menu())
            user_state.pop(message.from_user.id, None)
            return

        if promo["used_count"] >= promo["max_uses"]:
            await message.answer("❌ Promo code is fully used.", reply_markup=back_menu())
            user_state.pop(message.from_user.id, None)
            return

        if await has_user_used_promo(message.from_user.id, promo_code):
            await message.answer("❌ You already used this promo code.", reply_markup=back_menu())
            user_state.pop(message.from_user.id, None)
            return

        user_state[message.from_user.id] = {
            "mode": "premium_self",
            "promo_code": promo_code,
        }
        await message.answer(
            f"✅ Promo <code>{promo_code}</code> applied.\n"
            f"Discount: {promo['discount_percent']}%\n\n"
            "Now open Telegram Premium and choose a plan.",
            reply_markup=premium_plan_menu(),
        )
        return

    if mode == "premium_gift_wait_user_id":
        try:
            target_user_id = int(message.text.strip())
        except ValueError:
            await message.answer("Please send a valid numeric Telegram user ID.")
            return

        user_state[message.from_user.id] = {
            "mode": "premium_gift_ready",
            "target_user_id": target_user_id,
        }
        await message.answer(
            f"✅ Target user saved: <code>{target_user_id}</code>\nNow choose a Premium plan.",
            reply_markup=premium_plan_menu(),
        )
        return

    if mode == "game_id":
        sku = state["sku"]
        product = CATALOG[sku]
        player_id = message.text.strip()

        order_id = str(uuid.uuid4())
        payload = {
            "order_id": order_id,
            "sku": sku,
            "kind": "game_topup",
        }

        # CHANGE HERE:
        # Add more fields if you want, for example region/server/email/login.
        extra_data = {
            "player_id": player_id,
            "game": product.metadata["game"],
            "package": product.metadata["package"],
        }

        await save_order(
            order_id=order_id,
            user_id=message.from_user.id,
            username=message.from_user.username,
            sku=sku,
            category=product.category,
            amount_xtr=product.amount_xtr,
            payload=payload,
            extra_data=extra_data,
        )

        await bot.send_invoice(
            chat_id=message.chat.id,
            title=product.title,
            description=f"{product.description}\nPlayer ID: {player_id}",
            payload=json.dumps(payload, ensure_ascii=False),
            provider_token="",
            currency="XTR",
            prices=[LabeledPrice(label=product.title,
                                 amount=product.amount_xtr)],
            start_parameter=f"game_{sku}",
        )

        user_state.pop(message.from_user.id, None)
        return

    if mode == "review":
        await save_review(message.from_user.id, message.from_user.username, message.text)
        await bot.send_message(
            ADMIN_ID,
            "<b>New review</b>\n\n"
            f"From: @{message.from_user.username or 'no_username'}\n"
            f"User ID: <code>{message.from_user.id}</code>\n\n"
            f"{message.text}"
        )
        user_state.pop(message.from_user.id, None)
        await message.answer("📝 Thank you for your review!", reply_markup=back_menu())
        return

    if mode == "support":
        await bot.send_message(
            ADMIN_ID,
            "<b>New support request</b>\n\n"
            f"From: @{message.from_user.username or 'no_username'}\n"
            f"User ID: <code>{message.from_user.id}</code>\n\n"
            f"{message.text}"
        )
        user_state.pop(message.from_user.id, None)
        await message.answer("✅ Your message was sent to support.", reply_markup=back_menu())
        return


@dp.message(F.photo | F.video | F.document)
async def media_support_handler(message: Message):
    await safe_register_user(message)

    state = user_state.get(message.from_user.id)
    if not state or state.get("mode") != "support":
        return

    await bot.send_message(
        ADMIN_ID,
        "<b>New support media</b>\n\n"
        f"From: @{message.from_user.username or 'no_username'}\n"
        f"User ID: <code>{message.from_user.id}</code>\n"
        f"Name: {message.from_user.full_name}"
    )
    await message.forward(ADMIN_ID)

    user_state.pop(message.from_user.id, None)
    await message.answer("✅ Screenshot/video sent to support.", reply_markup=back_menu())


async def main():
    await init_db()
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
