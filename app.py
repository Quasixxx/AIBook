from flask import Flask, request, jsonify, render_template
import json
import re
import math
import os
import pandas as pd
import urllib.parse
import pickle
import time

app = Flask(__name__,
            template_folder='templates',
            static_folder='static')

app.config['TEMPLATES_AUTO_RELOAD'] = True

# ============================================================
# TF-IDF ВЕКТОРИЗАЦИЯ (умный поиск по описанию)
# ============================================================
vectorizer = None
book_vectors = None

try:
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.metrics.pairwise import cosine_similarity
    SKLEARN_AVAILABLE = True
except ImportError:
    SKLEARN_AVAILABLE = False
    print("️ Для TF-IDF установите: pip install scikit-learn")

# Custom Jinja2 filters
@app.template_filter('numfmt')
def numfmt(value):
    """Format number with space as thousands separator."""
    try:
        return f"{int(value):,}".replace(",", " ")
    except:
        return value

@app.template_filter('urlencode')
def urlencode(value):
    """URL encode a string."""
    return urllib.parse.quote(str(value))

# ============================================================
# DATA LOADING & CACHING (Performance Optimized)
# ============================================================
BOOKS_DB = []
CSV_FILE = 'google_books_1299.csv'
CACHE_FILE = 'books_cache.pkl'

def first_value(row, names, default=''):
    for name in names:
        if name in row and not pd.isna(row.get(name)): return row.get(name)
    return default

def parse_number(value, default=0, as_float=False):
    if value is None or pd.isna(value): return float(default) if as_float else int(default)
    text = str(value).strip()
    if not text or text.lower() in ('nan', 'none', 'null'): return float(default) if as_float else int(default)
    text = text.replace('\xa0', '').replace(' ', '').replace(',', '.') if as_float else text.replace(',', '').replace(' ', '')
    try: return float(text) if as_float else int(float(text))
    except:
        match = re.search(r'\d+(?:[\.,]\d+)?', text)
        if match:
            try:
                num_str = match.group(0).replace(',', '.')
                return float(num_str) if as_float else int(float(num_str))
            except: pass
        return float(default) if as_float else int(default)

def load_data():
    global BOOKS_DB
    import pickle
    
    if os.path.exists(CACHE_FILE):
        try:
            with open(CACHE_FILE, 'rb') as f:
                BOOKS_DB = pickle.load(f)
            print(f"🚀 Loaded {len(BOOKS_DB)} books from CACHE (Instant)")
            return
        except: pass

    if os.path.exists(CSV_FILE):
        try:
            df = pd.read_csv(CSV_FILE)
            df.columns = [c.lower() for c in df.columns]
            t_col = next((c for c in ['title', 'name'] if c in df.columns), None)
            a_col = next((c for c in ['authors', 'author'] if c in df.columns), None)
            
            if t_col and a_col:
                v_col = next((c for c in ['ratings_count', 'voters'] if c in df.columns), None)
                if v_col: df = df.sort_values(v_col, ascending=False)
                df = df.drop_duplicates(subset=[t_col, a_col], keep='first')

            for _, row in df.iterrows():
                book_id = len(BOOKS_DB) + 1
                title = str(first_value(row, ['title', 'name'], 'Unknown'))
                authors = str(first_value(row, ['authors', 'author'], 'Unknown'))
                author = authors.split(';')[0] if ';' in authors else authors
                description = str(first_value(row, ['description', 'summary'], 'No description.'))
                raw_genre_str = str(first_value(row, ['categories', 'genres', 'genre'], 'fiction')).lower()
                
                genres = classify_genre(raw_genre_str, title, description)
                rating = parse_number(first_value(row, ['average_rating', 'rating'], 0), as_float=True)
                voters = parse_number(first_value(row, ['ratings_count', 'voters'], 0))
                pages = parse_number(first_value(row, ['page_count', 'pages'], 0))
                isbn = str(first_value(row, ['isbn13', 'isbn10', 'isbn'], '')).replace('.0', '')
                
                year_val = first_value(row, ['published_year', 'year'], 0)
                try:
                    found_year = re.search(r'\d{4}', str(year_val))
                    year = int(found_year.group(0)) if found_year else 0
                except: year = 0

                BOOKS_DB.append({
                    "id": book_id, "title": title, "author": author,
                    "genres": genres, "description": description[:250] + "...",
                    "rating": rating, "voters": voters, "isbn": isbn,
                    "year": year, "page_count": pages,
                    "length": "short" if pages < 250 else "long" if pages > 450 else "medium",
                    "age_category": "children" if any(k in raw_genre_str for k in ['child', 'juv']) else "adult",
                    "language": str(first_value(row, ['language', 'lang'], 'english')).lower()
                })
            
            with open(CACHE_FILE, 'wb') as f:
                pickle.dump(BOOKS_DB, f)
            print(f"✅ Cached {len(BOOKS_DB)} books.")
        except Exception as e:
            print(f"❌ Error: {e}")
            load_mock_data()
    else:
        load_mock_data()

def load_mock_data():
    global BOOKS_DB
    # Fallback to the original 20 books if CSV is missing
    BOOKS_DB = [
        {"id": 1, "title": "Ведьмак: Последнее желание", "author": "Анджей Сапковский", "genres": ["fantasy", "adventure"], "description": "История о ведьмаке Геральте...", "rating": 4.8, "voters": 150000, "isbn": "9780575082441", "year": 1993, "language": "russian", "page_count": 288, "length": "medium", "age_category": "adult"},
        {"id": 2, "title": "Гарри Поттер и Философский камень", "author": "Дж.К. Роулинг", "genres": ["fantasy", "adventure"], "description": "Одиннадцатилетний мальчик узнаёт...", "rating": 4.9, "voters": 2500000, "isbn": "9780545010221", "year": 1997, "language": "russian", "page_count": 320, "length": "medium", "age_category": "children"},
        {"id": 8, "title": "Хоббит", "author": "Дж.Р.Р. Толкин", "genres": ["fantasy", "adventure"], "description": "Бильбо Бэггинс, хоббит, любящий тихую жизнь...", "rating": 4.8, "voters": 3000000, "isbn": "9780547928227", "year": 1937, "language": "russian", "page_count": 310, "length": "medium", "age_category": "children"},
        {"id": 10, "title": "1984", "author": "Джордж Оруэлл", "genres": ["science fiction", "classics"], "description": "Классическая антиутопия...", "rating": 4.7, "voters": 4000000, "isbn": "9780451524935", "year": 1949, "language": "russian", "page_count": 328, "length": "medium", "age_category": "adult"}
    ]

# ============================================================
# СПРАВОЧНИКИ
# ============================================================
# Улучшенный маппинг жанров для датасета
GENRE_MAPPING = {
    "fantasy": {"name": "Фэнтези", "icon": "🐉", "keywords": ["fantasy", "magic", "dragon", "wizard", "witch", "sorcery", "myth"]},
    "science fiction": {"name": "Фантастика", "icon": "🚀", "keywords": ["science fiction", "sci-fi", "scifi", "space", "alien", "robot", "future", "dystopian", "time travel"]},
    "mystery": {"name": "Детектив", "icon": "🕵️", "keywords": ["mystery", "detective", "crime", "investigation", "murder", "sleuth"]},
    "thriller": {"name": "Триллер", "icon": "🔪", "keywords": ["thriller", "suspense", "psychological", "killer", "spy", "conspiracy", "danger", "terror"]},
    "horror": {"name": "Ужасы", "icon": "👻", "keywords": ["horror", "ghost", "scary", "vampire", "monster", "supernatural", "haunted"]},
    "romance": {"name": "Романтика", "icon": "💕", "keywords": ["romance", "love", "relationship", "passion", "wedding"]},
    "adventure": {"name": "Приключения", "icon": "🗺️", "keywords": ["adventure", "quest", "journey", "exploration", "survival", "travel"]},
    "classics": {"name": "Классика", "icon": "🏛️", "keywords": ["classics", "classic", "classic literature", "literary", "fiction / literary"]},
    "history": {"name": "История", "icon": "📜", "keywords": ["history", "historical", "war", "ancient", "civilization"]},
    "biography": {"name": "Биография", "icon": "👤", "keywords": ["biography", "memoir", "autobiography", "life of"]},
    "comics": {"name": "Комиксы", "icon": "💥", "keywords": ["comics", "comic", "graphic novel", "manga"]},
}

def get_display_genres():
    """Возвращает список жанров для отображения в интерфейсе."""
    display_genres = []
    for g_id, info in GENRE_MAPPING.items():
        display_genres.append({
            "id": g_id,
            "name": info["name"],
            "en": g_id,
            "icon": info["icon"]
        })
    return display_genres

POPULAR_GENRES = get_display_genres()

POPULAR_AUTHORS = [
    {"name": "Стивен Кинг", "en": "Stephen King"},
    {"name": "Дж.К. Роулинг", "en": "J.K. Rowling"},
    {"name": "Джордж Р.Р. Мартин", "en": "George R.R. Martin"},
    {"name": "Анджей Сапковский", "en": "Andrzej Sapkowski"},
    {"name": "Дж.Р.Р. Толкин", "en": "J.R.R. Tolkien"}
]

def normalize_genre_query(value):
    """Converts Russian/English UI genre labels to internal genre ids."""
    value = str(value or '').strip().lower()
    if not value or value in ('any', 'all', 'не важно'):
        return ''

    for g_id, info in GENRE_MAPPING.items():
        names = [g_id, info['name'].lower(), info.get('en', g_id).lower()]
        if value in names or any(value in n or n in value for n in names):
            return g_id
    return value

def classify_genre(raw_genre, title='', description=''):
    """Assigns multiple UI genre ids to a book from raw Google Books categories."""
    blob = f"{raw_genre} {title} {description}".lower()
    matches = set()

    for g_id, info in GENRE_MAPPING.items():
        if g_id in blob or any(kw in blob for kw in info['keywords']):
            matches.add(g_id)
            
    return list(matches) if matches else ['fiction']

def book_matches_genre(book, genre_id):
    """Checks genre against normalized and raw text fields."""
    genre_id = normalize_genre_query(genre_id)
    if not genre_id:
        return True

    # Check if the normalized ID is in the book's genre list
    if genre_id in book.get('genres', []):
        return True

    info = GENRE_MAPPING.get(genre_id, {"keywords": [genre_id]})
    blob = " ".join([
        str(book.get('raw_genre', '')),
        str(book.get('title', '')),
        str(book.get('description', '')),
    ]).lower()
    return genre_id in blob or any(kw in blob for kw in info['keywords'])

def popular_books_for_genre(genre_id='', limit=200):
    """Returns popular books for a genre, never an empty list."""
    genre_id = normalize_genre_query(genre_id)
    if genre_id and genre_id != 'all':
        matches = [b for b in BOOKS_DB if book_matches_genre(b, genre_id)]
    else:
        matches = BOOKS_DB[:]

    if not matches:
        matches = BOOKS_DB[:]

    matches.sort(key=lambda b: (b.get('voters', 0), b.get('rating', 0)), reverse=True)
    return matches[:limit]

# Load data on start
load_data()

# ============================================================
# TF-IDF ВЕКТОРИЗАЦИЯ (после загрузки данных)
# ============================================================
def build_tfidf_index():
    global vectorizer, book_vectors
    if not SKLEARN_AVAILABLE or not BOOKS_DB:
        return
    
    print("\n🔍 Векторизация описаний книг через TF-IDF...")
    start_time = time.time()
    
    # Создаём корпус из названий + описаний (название с двойным весом)
    corpus = []
    for book in BOOKS_DB:
        text = f"{book['title']} {book['title']} {book['description']} {book['author']}"
        corpus.append(text)
    
    # Создаём векторизатор с русскими и английскими стоп-словами
    vectorizer = TfidfVectorizer(
        max_features=5000,
        ngram_range=(1, 2),
        stop_words='english',
        sublinear_tf=True
    )
    
    book_vectors = vectorizer.fit_transform(corpus)
    elapsed = time.time() - start_time
    
    print(f"✅ TF-IDF матрица: {book_vectors.shape[0]} книг x {book_vectors.shape[1]} признаков")
    print(f" Векторизация завершена за {elapsed:.2f} сек\n")

def search_by_interests(interests, candidate_books):
    """Дополнительная сортировка по TF-IDF схожести с запросом."""
    global vectorizer, book_vectors
    if not SKLEARN_AVAILABLE or vectorizer is None or not interests or not candidate_books:
        return candidate_books
    
    try:
        # Создаём индекс для быстрых lookup
        book_index = {b['id']: i for i, b in enumerate(BOOKS_DB)}
        candidate_ids = [b['id'] for b in candidate_books]
        candidate_indices = [book_index[cid] for cid in candidate_ids if cid in book_index]
        
        if not candidate_indices:
            return candidate_books
        
        # Векторизуем запрос
        query_vec = vectorizer.transform([interests])
        similarities = cosine_similarity(query_vec, book_vectors[candidate_indices])[0]
        
        # Добавляем схожесть в результат и сортируем
        scored = list(zip(candidate_books, similarities))
        scored.sort(key=lambda x: x[1], reverse=True)
        
        return [book for book, _ in scored]
    except Exception as e:
        print(f"⚠️ TF-IDF ошибка: {e}")
        return candidate_books

build_tfidf_index()

# ============================================================
# УТИЛИТЫ
# ============================================================
def cover_url(isbn):
    """Формирует URL обложки через OpenLibrary."""
    isbn_clean = re.sub(r'[^0-9Xx]', '', str(isbn))
    if isbn_clean and len(isbn_clean) >= 10:
        # Используем Medium размер для экономии памяти и трафика на слабых ПК
        return f"https://covers.openlibrary.org/b/isbn/{isbn_clean}-M.jpg"
    return ""

def filter_books(data):
    """Фильтрация книг по параметрам."""
    title = data.get('title', '').strip().lower()
    genre = normalize_genre_query(data.get('genre', ''))
    author = data.get('author', '').strip().lower()
    language = data.get('book_language', 'any')
    age = data.get('age', 'any')
    length = data.get('length', 'any')
    year = data.get('year', 'any')
    interests = data.get('interests', '').strip().lower()

    results = []
    for book in BOOKS_DB:
        match_title = not title or title in book['title'].lower()
        match_genre = not genre or book_matches_genre(book, genre)
        match_interests = not interests or (
            interests in book['description'].lower() or
            interests in book['title'].lower() or
            interests in book.get('raw_genre', '').lower()
        )
        text_match = (not genre and not interests) or match_genre or match_interests
        match_author = not author or author in book['author'].lower()
        match_lang = language == 'any' or book['language'] == language
        match_age = age == 'any' or book['age_category'] == age
        match_length = length == 'any' or book['length'] == length

        match_year = True
        if year != 'any':
            if year == '2020': match_year = book['year'] >= 2020
            elif year == '2010': match_year = 2010 <= book['year'] < 2020
            elif year == '2000': match_year = 2000 <= book['year'] < 2010
            elif year == 'old': match_year = book['year'] < 2000

        if match_title and text_match and match_author and match_lang and match_age and match_length and match_year:
            results.append(book)

    # Если есть текстовый запрос — применяем TF-IDF для умной сортировки
    if interests:
        results = search_by_interests(interests, results)
    else:
        # Обычная сортировка по рейтингу и популярности
        results.sort(key=lambda x: (x.get('rating', 0), x.get('voters', 0)), reverse=True)
    
    return results[:30]

def format_book(book):
    book_genres = book.get("genres", ["fiction"])
    
    formatted_genres = []
    # Always include normalized genres for display
    for gid in book_genres:
        info = GENRE_MAPPING.get(gid, {"name": gid.capitalize(), "icon": "📚"})
        formatted_genres.append({
            "id": gid,
            "name": info["name"],
            "icon": info.get("icon", "📚")
        })

    return {
        "id": book["id"],
        "title": book["title"],
        "author": book["author"],
        "genres": formatted_genres,
        "raw_genre": book.get("raw_genre", ""),
        "description": book["description"],
        "rating": book["rating"],
        "voters": book["voters"],
        "isbn": book["isbn"],
        "cover": cover_url(book["isbn"]),
        "year": book["year"],
        "page_count": book["page_count"],
        "length": book["length"],
        "age_category": book["age_category"],
        "language": book["language"]
    }

# ============================================================
# МАРШРУТЫ
# ============================================================

@app.route("/")
def home():
    return render_template("index.html",
                           genres=POPULAR_GENRES,
                           authors=POPULAR_AUTHORS)

BOOKS_PER_PAGE = 12

@app.route("/popular")
def popular_page():
    return render_template("popular.html", genres=POPULAR_GENRES)

@app.route("/api/popular")
def api_popular():
    genre = request.args.get('genre', 'all')
    page = int(request.args.get('page', 1))
    
    books = popular_books_for_genre(genre, limit=200)
    
    total = len(books)
    total_pages = math.ceil(total / BOOKS_PER_PAGE)
    start = (page - 1) * BOOKS_PER_PAGE
    end = start + BOOKS_PER_PAGE
    
    return jsonify({
        "books": [format_book(b) for b in books[start:end]],
        "total": total,
        "page": page,
        "total_pages": total_pages,
        "genre": genre
    })

@app.route("/api/books")
def api_books():
    page = int(request.args.get('page', 1))
    data = {
        'title': request.args.get('title', ''),
        'genre': request.args.get('genre', ''),
        'author': request.args.get('author', ''),
        'book_language': request.args.get('book_language', 'any'),
        'age': request.args.get('age', 'any'),
        'length': request.args.get('length', 'any'),
        'year': request.args.get('year', 'any'),
        'interests': request.args.get('interests', ''),
    }
    
    all_results = filter_books(data)
    total = len(all_results)
    total_pages = math.ceil(total / BOOKS_PER_PAGE)
    start = (page - 1) * BOOKS_PER_PAGE
    end = start + BOOKS_PER_PAGE
    
    return jsonify({
        "books": [format_book(b) for b in all_results[start:end]],
        "total": total,
        "page": page,
        "total_pages": total_pages
    })

if __name__ == "__main__":
    app.run(debug=True, port=5000)
