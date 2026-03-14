import json
import time
import uuid
import aiosqlite

DB_PATH = "shop.db"


async def init_db():
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY,
            username TEXT,
            full_name TEXT,
            referred_by INTEGER,
            referral_balance INTEGER DEFAULT 0,
            created_at INTEGER NOT NULL
        )
        """)

        await db.execute("""
        CREATE TABLE IF NOT EXISTS orders (
            id TEXT PRIMARY KEY,
            user_id INTEGER NOT NULL,
            username TEXT,
            sku TEXT NOT NULL,
            category TEXT NOT NULL,
            amount_xtr INTEGER NOT NULL,
            status TEXT NOT NULL,
            payload TEXT NOT NULL,
            extra_data TEXT,
            telegram_payment_charge_id TEXT,
            created_at INTEGER NOT NULL
        )
        """)

        await db.execute("""
        CREATE TABLE IF NOT EXISTS reviews (
            id TEXT PRIMARY KEY,
            user_id INTEGER NOT NULL,
            username TEXT,
            text TEXT NOT NULL,
            created_at INTEGER NOT NULL
        )
        """)

        await db.execute("""
        CREATE TABLE IF NOT EXISTS promo_codes (
            code TEXT PRIMARY KEY,
            discount_percent INTEGER NOT NULL,
            max_uses INTEGER NOT NULL DEFAULT 1,
            used_count INTEGER NOT NULL DEFAULT 0,
            is_active INTEGER NOT NULL DEFAULT 1,
            created_at INTEGER NOT NULL
        )
        """)

        await db.execute("""
        CREATE TABLE IF NOT EXISTS user_promo_usage (
            id TEXT PRIMARY KEY,
            user_id INTEGER NOT NULL,
            promo_code TEXT NOT NULL,
            created_at INTEGER NOT NULL
        )
        """)

        await db.commit()


async def register_user(user_id: int, username: str | None, full_name: str, referred_by: int | None = None):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
        INSERT OR IGNORE INTO users (user_id, username, full_name, referred_by, created_at)
        VALUES (?, ?, ?, ?, ?)
        """, (user_id, username, full_name, referred_by, int(time.time())))
        await db.commit()


async def update_user_info(user_id: int, username: str | None, full_name: str):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
        UPDATE users
        SET username = ?, full_name = ?
        WHERE user_id = ?
        """, (username, full_name, user_id))
        await db.commit()


async def get_user(user_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM users WHERE user_id = ?", (user_id,)) as cursor:
            return await cursor.fetchone()


async def get_all_user_ids():
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute("SELECT user_id FROM users") as cursor:
            rows = await cursor.fetchall()
            return [row[0] for row in rows]


async def add_referral_bonus(user_id: int, amount: int):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
        UPDATE users
        SET referral_balance = referral_balance + ?
        WHERE user_id = ?
        """, (amount, user_id))
        await db.commit()


async def save_order(order_id, user_id, username, sku, category, amount_xtr, payload, extra_data=None):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
        INSERT INTO orders (
            id, user_id, username, sku, category, amount_xtr,
            status, payload, extra_data, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            order_id,
            user_id,
            username,
            sku,
            category,
            amount_xtr,
            "pending_payment",
            json.dumps(payload, ensure_ascii=False),
            json.dumps(extra_data or {}, ensure_ascii=False),
            int(time.time()),
        ))
        await db.commit()


async def get_order(order_id):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM orders WHERE id = ?", (order_id,)) as cursor:
            return await cursor.fetchone()


async def get_user_orders(user_id, limit=10):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("""
            SELECT * FROM orders
            WHERE user_id = ?
            ORDER BY created_at DESC
            LIMIT ?
        """, (user_id, limit)) as cursor:
            return await cursor.fetchall()


async def get_last_orders(limit=20):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("""
            SELECT * FROM orders
            ORDER BY created_at DESC
            LIMIT ?
        """, (limit,)) as cursor:
            return await cursor.fetchall()


async def mark_paid(order_id, charge_id):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
        UPDATE orders
        SET status = ?, telegram_payment_charge_id = ?
        WHERE id = ?
        """, ("paid", charge_id, order_id))
        await db.commit()


async def mark_done(order_id):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("UPDATE orders SET status = ? WHERE id = ?", ("done", order_id))
        await db.commit()


async def mark_failed(order_id):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("UPDATE orders SET status = ? WHERE id = ?", ("failed", order_id))
        await db.commit()


async def save_review(user_id, username, text):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
        INSERT INTO reviews (id, user_id, username, text, created_at)
        VALUES (?, ?, ?, ?, ?)
        """, (str(uuid.uuid4()), user_id, username, text, int(time.time())))
        await db.commit()


async def create_promo_code(code: str, discount_percent: int, max_uses: int):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
        INSERT OR REPLACE INTO promo_codes (
            code, discount_percent, max_uses, used_count, is_active, created_at
        ) VALUES (?, ?, ?, 0, 1, ?)
        """, (code.upper(), discount_percent, max_uses, int(time.time())))
        await db.commit()


async def get_promo_code(code: str):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM promo_codes WHERE code = ?", (code.upper(),)) as cursor:
            return await cursor.fetchone()


async def has_user_used_promo(user_id: int, code: str):
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute("""
        SELECT 1 FROM user_promo_usage WHERE user_id = ? AND promo_code = ?
        """, (user_id, code.upper())) as cursor:
            row = await cursor.fetchone()
            return row is not None


async def apply_promo_usage(user_id: int, code: str):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
        INSERT INTO user_promo_usage (id, user_id, promo_code, created_at)
        VALUES (?, ?, ?, ?)
        """, (str(uuid.uuid4()), user_id, code.upper(), int(time.time())))

        await db.execute("""
        UPDATE promo_codes
        SET used_count = used_count + 1
        WHERE code = ?
        """, (code.upper(),))
        await db.commit()


async def get_stats():
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute("SELECT COUNT(*) FROM users") as c1:
            total_users = (await c1.fetchone())[0]

        async with db.execute("SELECT COUNT(*) FROM orders") as c2:
            total_orders = (await c2.fetchone())[0]

        async with db.execute("SELECT COUNT(*) FROM orders WHERE status = 'done'") as c3:
            done_orders = (await c3.fetchone())[0]

        async with db.execute("SELECT COUNT(*) FROM reviews") as c4:
            total_reviews = (await c4.fetchone())[0]

        async with db.execute("SELECT COALESCE(SUM(amount_xtr), 0) FROM orders WHERE status IN ('paid', 'done')") as c5:
            total_revenue = (await c5.fetchone())[0]

        return {
            "total_users": total_users,
            "total_orders": total_orders,
            "done_orders": done_orders,
            "total_reviews": total_reviews,
            "total_revenue": total_revenue,
        }
