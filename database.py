import aiosqlite

DB_NAME = "bot_database.sqlite3"

async def init_db():
    async with aiosqlite.connect(DB_NAME) as db:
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
                FOREIGN KEY(user_id) REFERENCES users(user_id)
            )
        ''')
        await db.commit()

async def add_user_if_not_exists(user_id: int):
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute('INSERT OR IGNORE INTO users (user_id) VALUES (?)', (user_id,))
        await db.commit()

async def add_movie_to_history(user_id: int, movie_id: int):
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute('INSERT INTO watch_history (user_id, movie_id) VALUES (?, ?)', (user_id, movie_id))
        await db.commit()

async def get_user_history(user_id: int) -> list:
    async with aiosqlite.connect(DB_NAME) as db:
        async with db.execute('SELECT movie_id FROM watch_history WHERE user_id = ?', (user_id,)) as cursor:
            rows = await cursor.fetchall()
            return [row[0] for row in rows]

async def clear_user_history(user_id: int):
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute('DELETE FROM watch_history WHERE user_id = ?', (user_id,))
        await db.commit()
