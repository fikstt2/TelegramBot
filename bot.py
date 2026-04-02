import asyncio
import logging
from aiogram import Bot, Dispatcher
from config import BOT_TOKEN
from handlers import router
import database

async def main():
    if not BOT_TOKEN:
        logging.error("BOT_TOKEN is missing! Please set it in .env")
        return

    logging.basicConfig(level=logging.INFO)
    
    # Initialize SQLite database
    await database.init_db()

    bot = Bot(token=BOT_TOKEN)
    dp = Dispatcher()
    
    dp.include_router(router)
    
    logging.info("Starting bot...")
    await bot.delete_webhook(drop_pending_updates=True)
    await dp.start_polling(bot)

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
