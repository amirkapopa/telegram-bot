import os
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = "8545631557:AAHySdiHl23fZ1yrKlCLnQhbPAnknNUhoXk"
ADMIN_ID = 8545631557
BOT_USERNAME = os.getenv("DonyaAmir_bot", "")
ADMIN_USERNAME = os.getenv("cperb", "")

if not BOT_TOKEN:
    raise RuntimeError("BOT_TOKEN is missing in .env")

if not ADMIN_ID:
    raise RuntimeError("ADMIN_ID is missing in .env")
