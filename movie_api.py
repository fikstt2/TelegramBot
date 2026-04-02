import aiohttp
from config import TMDB_API_KEY
import random
import logging
BASE_URL = "https://api.themoviedb.org/3"

async def discover_movie(genre_id: int, year_from: int, year_to: int, is_adult: bool, excluded_ids: list) -> dict:
    if not TMDB_API_KEY:
        return None

    # В TMDB include_adult влияет на откровенный контент. R-рейтинг тоже можно ограничить через certification,
    # Но для упрощения используем параметр include_adult и certification для США.
    
    params = {
        "api_key": TMDB_API_KEY,
        "language": "ru-RU",
        "with_genres": str(genre_id),
        "primary_release_date.gte": f"{year_from}-01-01",
        "primary_release_date.lte": f"{year_to}-12-31",
        "sort_by": "popularity.desc",
        "page": 1
    }
    
    if not is_adult:
        params["certification_country"] = "US"
        params["certification.lte"] = "PG-13"  # Исключаем R и NC-17
        params["include_adult"] = "false"
    else:
        params["include_adult"] = "true"

    async with aiohttp.ClientSession() as session:
        # Пытаемся взять случайный фильм из первых 3 страниц (чтобы была вариативность)
        page = random.randint(1, 3)
        params["page"] = page
        
        async with session.get(f"{BASE_URL}/discover/movie", params=params) as resp:
            if resp.status == 200:
                data = await resp.json()
                movies = data.get("results", [])
                
                # Фильтруем те, что уже есть в истории
                unseen_movies = [m for m in movies if m["id"] not in excluded_ids]
                
                if unseen_movies:
                    # Возвращаем случайный из непросмотренных
                    return random.choice(unseen_movies)
                elif movies:
                    # Если все просмотрены на этой странице, можно просто вернуть первый попавшийся
                    # Но лучше сказать, что нет новых. Здесь возвращаем None как признак
                    logging.warning(f"All movies on page {page} already seen.")
                    return None
                else:
                    logging.warning(f"No movies returned by TMDB for page {page}. Params: {params}")
            else:
                text = await resp.text()
                logging.error(f"TMDB API error: {resp.status} - {text}")
            return None
