from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import StatesGroup, State

import database
from movie_api import discover_movie

router = Router()

class RecommendFlow(StatesGroup):
    genre = State()
    decade = State()
    adult = State()

GENRES = {
    "Боевик": 28,
    "Комедия": 35,
    "Драма": 18,
    "Ужасы": 27,
    "Фантастика": 878,
    "Мелодрама": 10749
}

DECADES = {
    "2020-е": (2020, 2029),
    "2010-е": (2010, 2019),
    "2000-е": (2000, 2009),
    "1990-е": (1990, 1999),
    "Старше": (1900, 1989)
}

@router.message(Command("start"))
async def cmd_start(message: Message):
    await database.add_user_if_not_exists(message.from_user.id)
    await message.answer("Привет! Я бот для рекомендаций фильмов. 🍿\nИспользуй команду /recommend, чтобы подобрать фильм на вечер.\nЕсли хочешь сбросить рекомендации, используй /clear_history.")

@router.message(Command("clear_history"))
async def cmd_clear(message: Message):
    await database.clear_user_history(message.from_user.id)
    await message.answer("✅ Ваша история просмотренных фильмов очищена!")


# --- Recommendation Flow ---

@router.message(Command("recommend"))
async def cmd_recommend(message: Message, state: FSMContext):
    await database.add_user_if_not_exists(message.from_user.id)
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=g_name, callback_data=f"genre_{g_id}")] for g_name, g_id in GENRES.items()
    ])
    await message.answer("Выберите жанр:", reply_markup=keyboard)
    await state.set_state(RecommendFlow.genre)

@router.callback_query(F.data.startswith("genre_"))
async def cb_genre(callback: CallbackQuery, state: FSMContext):
    genre_id = int(callback.data.split("_")[1])
    await state.update_data(genre_id=genre_id)
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=d_name, callback_data=f"decade_{d_name}")] for d_name in DECADES.keys()
    ])
    await callback.message.edit_text("Отлично! Теперь выберите период выхода фильма:", reply_markup=keyboard)
    await state.set_state(RecommendFlow.decade)

@router.callback_query(F.data.startswith("decade_"))
async def cb_decade(callback: CallbackQuery, state: FSMContext):
    decade_key = callback.data.split("_")[1]
    years = DECADES[decade_key]
    await state.update_data(year_from=years[0], year_to=years[1])
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="Да", callback_data="adult_1"),
            InlineKeyboardButton(text="Нет", callback_data="adult_0")
        ]
    ])
    await callback.message.edit_text("Вам есть 18 лет? (Это включит фильмы с возрастным ограничением)", reply_markup=keyboard)
    await state.set_state(RecommendFlow.adult)

@router.callback_query(F.data.startswith("adult_"))
async def cb_adult(callback: CallbackQuery, state: FSMContext):
    is_adult = callback.data.split("_")[1] == "1"
    
    data = await state.get_data()
    genre_id = data.get("genre_id")
    year_from = data.get("year_from")
    year_to = data.get("year_to")
    
    await callback.message.edit_text("⏳ Ищу фильмы для вас...")
    
    # Save the filter for the "Next" button functionality
    await state.update_data(is_adult=is_adult)
    
    await fetch_and_send_movie(callback.message, callback.from_user.id, genre_id, year_from, year_to, is_adult)

@router.callback_query(F.data == "next_movie")
async def cb_next_movie(callback: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    if "genre_id" not in data:
        await callback.message.answer("Ваша сессия поиска истекла. Начните сначала с /recommend")
        return
    
    await callback.message.edit_reply_markup(reply_markup=None) # Убираем кнопку с прошлого сообщения
    await fetch_and_send_movie(
        callback.message, 
        callback.from_user.id, 
        data["genre_id"], 
        data["year_from"], 
        data["year_to"], 
        data["is_adult"]
    )

async def fetch_and_send_movie(message, user_id, genre_id, year_from, year_to, is_adult):
    history = await database.get_user_history(user_id)
    
    movie = await discover_movie(genre_id, year_from, year_to, is_adult, history)
    
    if not movie:
        await message.answer("К сожалению, я не нашел новых фильмов по вашему запросу. Возможно, вы пересмотрели всё в этой категории! Попробуйте другие параметры или нажмите /clear_history.")
        return

    movie_id = movie["id"]
    title = movie.get("title", "Без названия")
    overview = movie.get("overview", "Описание отсутствует.")
    release_date = movie.get("release_date", "????-??-??")
    poster_path = movie.get("poster_path")

    # Сохраняем в историю
    await database.add_movie_to_history(user_id, movie_id)

    text = f"🍿 **{title}** ({release_date[:4]})\n\n{overview}"
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Следующий фильм ➡️", callback_data="next_movie")]
    ])

    if poster_path:
        poster_url = f"https://image.tmdb.org/t/p/w500{poster_path}"
        # Отправляем фото
        # Если мы вызываем это из callback, у нас message - это объект из callback, лучше отвечать новым
        await message.answer_photo(photo=poster_url, caption=text, reply_markup=keyboard, parse_mode="Markdown")
    else:
        await message.answer(text, reply_markup=keyboard, parse_mode="Markdown")

