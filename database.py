import aiosqlite

DB_NAME = "bot_database.sqlite3"

async def init_db():
    async with aiosqlite.connect(DB_NAME) as db:
        # Drop existing tables to recreate with new schema
        await db.execute('DROP TABLE IF EXISTS watch_history')
        await db.execute('DROP TABLE IF EXISTS wishlist')
        
        await db.execute('''
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY
            )
        ''')
        await db.execute('''
            CREATE TABLE IF NOT EXISTS watch_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                movie_id INTEGER,
                movie_title TEXT,
                FOREIGN KEY(user_id) REFERENCES users(user_id)
            )
        ''')
        await db.execute('''
            CREATE TABLE IF NOT EXISTS wishlist (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                movie_id INTEGER,
                movie_title TEXT,
                FOREIGN KEY(user_id) REFERENCES users(user_id)
            )
        ''')
        await db.commit()

async def add_user_if_not_exists(user_id: int):
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute('INSERT OR IGNORE INTO users (user_id) VALUES (?)', (user_id,))
        await db.commit()

async def add_movie_to_history(user_id: int, movie_id: int, movie_title: str):
    async with aiosqlite.connect(DB_NAME) as db:
        cursor = await db.execute('SELECT 1 FROM watch_history WHERE user_id = ? AND movie_id = ?', (user_id, movie_id))
        row = await cursor.fetchone()
        if not row:
            await db.execute('INSERT INTO watch_history (user_id, movie_id, movie_title) VALUES (?, ?, ?)', (user_id, movie_id, movie_title))
            await db.commit()

async def add_movie_to_wishlist(user_id: int, movie_id: int, movie_title: str):
    async with aiosqlite.connect(DB_NAME) as db:
        cursor = await db.execute('SELECT 1 FROM wishlist WHERE user_id = ? AND movie_id = ?', (user_id, movie_id))
        row = await cursor.fetchone()
        if not row:
            await db.execute('INSERT INTO wishlist (user_id, movie_id, movie_title) VALUES (?, ?, ?)', (user_id, movie_id, movie_title))
            await db.commit()

async def get_user_history(user_id: int) -> list:
    async with aiosqlite.connect(DB_NAME) as db:
        async with db.execute('SELECT movie_id FROM watch_history WHERE user_id = ?', (user_id,)) as cursor:
            rows = await cursor.fetchall()
            return [row[0] for row in rows]

async def get_user_history_full(user_id: int) -> list:
    async with aiosqlite.connect(DB_NAME) as db:
        async with db.execute('SELECT movie_title FROM watch_history WHERE user_id = ?', (user_id,)) as cursor:
            rows = await cursor.fetchall()
            return [row[0] for row in rows]

async def get_user_wishlist_items(user_id: int) -> list:
    async with aiosqlite.connect(DB_NAME) as db:
        async with db.execute('SELECT movie_id, movie_title FROM wishlist WHERE user_id = ?', (user_id,)) as cursor:
            return await cursor.fetchall()

async def get_wishlist_movie_title(user_id: int, movie_id: int) -> str:
    async with aiosqlite.connect(DB_NAME) as db:
        async with db.execute('SELECT movie_title FROM wishlist WHERE user_id = ? AND movie_id = ?', (user_id, movie_id)) as cursor:
            row = await cursor.fetchone()
            return row[0] if row else None

async def remove_from_wishlist(user_id: int, movie_id: int):
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute('DELETE FROM wishlist WHERE user_id = ? AND movie_id = ?', (user_id, movie_id))
        await db.commit()

async def clear_user_history(user_id: int):
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute('DELETE FROM watch_history WHERE user_id = ?', (user_id,))
        await db.commit()

async def clear_user_wishlist(user_id: int):
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute('DELETE FROM wishlist WHERE user_id = ?', (user_id,))
        await db.commit()
