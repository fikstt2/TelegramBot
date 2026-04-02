from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton, ReplyKeyboardMarkup, KeyboardButton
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

main_menu = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="🎬 Подобрать фильм")],
        [KeyboardButton(text="📌 Вишлист"), KeyboardButton(text="👀 Просмотренные")],
        [KeyboardButton(text="🗑️ Очистить историю")]
    ],
    resize_keyboard=True
)

@router.message(Command("start"))
async def cmd_start(message: Message):
    await database.add_user_if_not_exists(message.from_user.id)
    await message.answer(
        "Привет! Я бот для рекомендаций фильмов. 🍿\n"
        "Воспользуйтесь кнопками ниже, чтобы выбрать действие.",
        reply_markup=main_menu
    )

@router.message(Command("clear_history"))
@router.message(F.text == "🗑️ Очистить историю")
async def cmd_clear(message: Message):
    await database.clear_user_history(message.from_user.id)
    await database.clear_user_wishlist(message.from_user.id)
    await message.answer("✅ Ваша история и вишлист очищены!", reply_markup=main_menu)

# --- Wishlist Management ---

async def send_wishlist_menu(message: Message, user_id: int):
    items = await database.get_user_wishlist_items(user_id)
    if not items:
        # If it's an edit, we edit_text, else we just answer. 
        # Actually this function handles both by using safe approach.
        await message.edit_text("Ваш вишлист теперь пуст.", reply_markup=None)
    else:
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text=title, callback_data=f"wish_manage_{m_id}")]
            for m_id, title in items
        ])
        await message.edit_text("📌 <b>Ваш Вишлист:</b>\nВыберите фильм для управления:", reply_markup=keyboard, parse_mode="HTML")

@router.message(F.text == "📌 Вишлист")
async def cmd_wishlist(message: Message):
    items = await database.get_user_wishlist_items(message.from_user.id)
    if not items:
        await message.answer("Ваш вишлист пока пуст. Используйте 'Подобрать фильм', чтобы добавлять туда интересное!")
    else:
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text=title, callback_data=f"wish_manage_{m_id}")]
            for m_id, title in items
        ])
        await message.answer("📌 <b>Ваш Вишлист:</b>\nВыберите фильм для управления:", reply_markup=keyboard, parse_mode="HTML")

@router.callback_query(F.data.startswith("wish_manage_"))
async def cb_wish_manage(callback: CallbackQuery):
    movie_id = int(callback.data.split("_")[2])
    title = await database.get_wishlist_movie_title(callback.from_user.id, movie_id)
    if not title:
        await callback.answer("Фильм не найден в вишлисте.", show_alert=True)
        return

    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="❌ Удалить", callback_data=f"wish_del_{movie_id}")],
        [InlineKeyboardButton(text="👁 В просмотренные", callback_data=f"wish_to_watch_{movie_id}")],
        [InlineKeyboardButton(text="🔙 Назад", callback_data="wish_back")]
    ])
    await callback.message.edit_text(f"🎬 <b>{title}</b>\nВыберите действие:", reply_markup=keyboard, parse_mode="HTML")

@router.callback_query(F.data.startswith("wish_del_"))
async def cb_wish_del(callback: CallbackQuery):
    movie_id = int(callback.data.split("_")[2])
    await database.remove_from_wishlist(callback.from_user.id, movie_id)
    await callback.answer("Удалено из вишлиста!")
    await send_wishlist_menu(callback.message, callback.from_user.id)

@router.callback_query(F.data.startswith("wish_to_watch_"))
async def cb_wish_to_watch(callback: CallbackQuery):
    # data is "wish_to_watch_123"
    movie_id = int(callback.data.split("_")[3])
    title = await database.get_wishlist_movie_title(callback.from_user.id, movie_id)
    if title:
        await database.remove_from_wishlist(callback.from_user.id, movie_id)
        await database.add_movie_to_history(callback.from_user.id, movie_id, title)
        await callback.answer("Перенесено в просмотренные!")
    else:
        await callback.answer("Ошибка: фильм не найден.")
    await send_wishlist_menu(callback.message, callback.from_user.id)

@router.callback_query(F.data == "wish_back")
async def cb_wish_back(callback: CallbackQuery):
    await send_wishlist_menu(callback.message, callback.from_user.id)


@router.message(F.text == "👀 Просмотренные")
async def cmd_watched(message: Message):
    movies = await database.get_user_history_full(message.from_user.id)
    if not movies:
        await message.answer("Вы еще не просмотрели ни одного предложенного фильма.")
    else:
        text = "👀 <b>Просмотренные фильмы:</b>\n\n" + "\n".join(f"- {m}" for m in movies)
        await message.answer(text, parse_mode="HTML")

# --- Recommendation Flow ---

@router.message(Command("recommend"))
@router.message(F.text == "🎬 Подобрать фильм")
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
    
    await fetch_and_send_movie(callback.message, callback.from_user.id, genre_id, year_from, year_to, is_adult, state)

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
        data["is_adult"],
        state
    )

@router.callback_query(F.data == "add_wishlist")
async def cb_add_wishlist(callback: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    if "current_movie_id" in data:
        await database.add_movie_to_wishlist(callback.from_user.id, data["current_movie_id"], data["current_movie_title"])
        await callback.answer(f"✅ Добавлено в вишлист!", show_alert=False)
    else:
        await callback.answer("Ошибка: фильм не найден.", show_alert=True)

async def fetch_and_send_movie(message, user_id, genre_id, year_from, year_to, is_adult, state: FSMContext):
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

    # Сохраняем в историю и в state (чтобы кнопка wishlist сработала)
    await state.update_data(current_movie_id=movie_id, current_movie_title=title)
    await database.add_movie_to_history(user_id, movie_id, title)

    text = f"🍿 <b>{title}</b> ({release_date[:4]})\n\n{overview}"
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="📌 В вишлист", callback_data="add_wishlist"),
            InlineKeyboardButton(text="👁 Уже смотрел", callback_data="next_movie")
        ],
        [InlineKeyboardButton(text="➡️ Следующий фильм", callback_data="next_movie")]
    ])

    if poster_path:
        poster_url = f"https://image.tmdb.org/t/p/w500{poster_path}"
        await message.answer_photo(photo=poster_url, caption=text, reply_markup=keyboard, parse_mode="HTML")
    else:
        await message.answer(text, reply_markup=keyboard, parse_mode="HTML")
