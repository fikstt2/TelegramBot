import os
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN", "")
TMDB_API_KEY = os.getenv("TMDB_API_KEY", "")

if not BOT_TOKEN:
    print("Warning: BOT_TOKEN is not set.")

if not TMDB_API_KEY:
    print("Warning: TMDB_API_KEY is not set.")
