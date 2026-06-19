/* ============================================================
   AIBook — Client-Side JavaScript
   ============================================================ */

// ---- State ----
let currentLang = 'ru';
let genresOpen = false;
let authorsOpen = false;
let currentPage = 1;

// ---- Translations ----
const I18N = {
    ru: {
        badge: "Рекомендации на основе ИИ",
        tagline: "Искусственный интеллект подберёт книги специально для вас",
        form_title: "Расскажите о своих предпочтениях",
        title_label: "Название книги",
        title_placeholder: "Например: Властелин Колец...",
        genre_label: "Любимый жанр",
        genre_placeholder: "Например: фэнтези...",
        author_label: "Любимый автор",
        author_placeholder: "Например: Стивен Кинг...",
        popular_genres: "Популярные жанры",
        popular_authors: "Популярные авторы",
        show_btn: "Показать",
        hide_btn: "Скрыть",
        language_label: "Язык книги",
        lang_any: "Не важно",
        lang_ru: "🇷🇺 Русский",
        lang_en: "🇧 Английский",
        age_label: "Возрастная категория",
        age_any: "Не важно",
        age_child: "Детская",
        age_adult: "Взрослая",
        length_label: "Длина книги",
        len_any: "Не важно",
        len_short: "Короткая",
        len_medium: "Средняя",
        len_long: "Длинная",
        year_label: "Год издания",
        year_any: "Не важно",
        interests_label: "Ваши интересы",
        interests_placeholder: "Например: хочу что-то похожее на Ведьмака...",
        interests_hint: "Опишите сюжет или атмосферу, и ИИ найдет подходящее",
        submit_btn: "Подобрать книги",
        ai_analysis: "AI Анализ данных",
        recommendations: "Рекомендации для вас",
        found_books: "Найдено",
        no_books: "Книги не найдены",
        try_change: "Попробуйте изменить параметры поиска",
        read_book: "Читать книгу"
    },
    en: {
        badge: "AI-Based Recommendations",
        tagline: "Artificial Intelligence will select books just for you",
        form_title: "Tell us about your preferences",
        title_label: "Book Title",
        title_placeholder: "e.g., Lord of the Rings...",
        genre_label: "Favorite genre",
        genre_placeholder: "e.g., fantasy...",
        author_label: "Favorite author",
        author_placeholder: "e.g., Stephen King...",
        popular_genres: "Popular genres",
        popular_authors: "Popular authors",
        show_btn: "Show",
        hide_btn: "Hide",
        language_label: "Book language",
        lang_any: "Any",
        lang_ru: "🇷🇺 Russian",
        lang_en: "🇬🇧 English",
        age_label: "Age category",
        age_any: "Any",
        age_child: "Children's",
        age_adult: "Adult",
        length_label: "Book length",
        len_any: "Any",
        len_short: "Short",
        len_medium: "Medium",
        len_long: "Long",
        year_label: "Publication year",
        year_any: "Any",
        interests_label: "Your interests",
        interests_placeholder: "e.g., I want something like The Witcher...",
        interests_hint: "Describe the plot or atmosphere, and AI will find a match",
        submit_btn: "Find books",
        ai_analysis: "AI Data Analysis",
        recommendations: "Recommendations for you",
        found_books: "Found",
        no_books: "No books found",
        try_change: "Try changing your search parameters",
        read_book: "Read Book"
    }
};

// ---- Language Switcher ----
function switchLang(lang) {
    currentLang = lang;
    document.querySelectorAll('.lang-btn').forEach(b => {
        b.classList.toggle('active', b.dataset.lang === lang);
    });
    // Translate text content
    document.querySelectorAll('[data-i18n]').forEach(el => {
        const key = el.getAttribute('data-i18n');
        if (I18N[lang] && I18N[lang][key]) {
            el.textContent = I18N[lang][key];
        }
    });
    // Translate placeholders
    document.querySelectorAll('[data-i18n-placeholder]').forEach(el => {
        const key = el.getAttribute('data-i18n-placeholder');
        if (I18N[lang] && I18N[lang][key]) {
            el.placeholder = I18N[lang][key];
        }
    });
}

// ---- Genre / Author Suggestion Toggles ----
function toggleGenres() {
    genresOpen = !genresOpen;
    const el = document.getElementById('genreChips');
    el.classList.toggle('open', genresOpen);
    document.getElementById('genreArrow').style.transform = genresOpen ? 'rotate(180deg)' : 'rotate(0deg)';
    
    const t = I18N[currentLang];
    document.getElementById('genreBtnText').textContent = genresOpen ? t.hide_btn : t.show_btn;
}

function toggleAuthors() {
    authorsOpen = !authorsOpen;
    const el = document.getElementById('authorChips');
    el.classList.toggle('open', authorsOpen);
    document.getElementById('authorArrow').style.transform = authorsOpen ? 'rotate(180deg)' : 'rotate(0deg)';

    const t = I18N[currentLang];
    document.getElementById('authorBtnText').textContent = authorsOpen ? t.hide_btn : t.show_btn;
}

// ---- Select Genre / Author ----
function selectGenre(ruName, enName) {
    document.getElementById('genre').value = currentLang === 'ru' ? ruName : enName;
}

function selectAuthor(ruName, enName) {
    document.getElementById('author').value = currentLang === 'ru' ? ruName : enName;
}

// ---- Loading Animation ----
async function showLoading() {
    const overlay = document.getElementById('overlay');
    overlay.style.display = 'flex';

    const steps = [
        { status: "поиск", step: "Анализ запроса", confidence: "0.45" },
        { status: "обработка", step: "Поиск в базе данных", confidence: "0.78" },
        { status: "фильтрация", step: "AI обработка параметров", confidence: "0.92" },
        { status: "завершение", step: "Формирование результата", confidence: "0.99" }
    ];

    const jsonStatus = document.getElementById('jsonStatus');
    const jsonProgress = document.getElementById('jsonProgress');
    const jsonStep = document.getElementById('jsonStep');
    const jsonConfidence = document.getElementById('jsonConfidence');
    const progressBar = document.getElementById('jsonProgressBar');
    const stepIcons = document.querySelectorAll('.o-step');

    for (let i = 0; i < steps.length; i++) {
        // Update JSON text
        jsonStatus.textContent = `"${steps[i].status}"`;
        jsonStep.textContent = `"${steps[i].step}"`;
        jsonConfidence.textContent = steps[i].confidence;
        
        // Update Progress
        const progress = (i + 1) * 25;
        jsonProgress.textContent = progress;
        progressBar.style.width = `${progress}%`;

        // Update Icons
        stepIcons.forEach((icon, idx) => {
            icon.classList.toggle('active', idx === i);
        });

        // Delay for animation effect
        await new Promise(resolve => setTimeout(resolve, 500));
    }

    // Small extra delay at 100%
    await new Promise(resolve => setTimeout(resolve, 300));
    overlay.style.display = 'none';
}

function hideLoading() {
    // We don't hide immediately to allow animation to finish
    // document.getElementById('overlay').style.display = 'none';
}

// ---- Search ----
document.getElementById('searchForm').addEventListener('submit', async function(e) {
    e.preventDefault();
    currentPage = 1;
    await performSearch();
});

async function performSearch(page = 1) {
    const title = document.getElementById('title').value.trim();
    const genre = document.getElementById('genre').value.trim();
    const author = document.getElementById('author').value.trim();
    const interests = document.getElementById('interests').value.trim();

    if (!title && !genre && !author && !interests) return;

    const params = {
        title, genre, author, interests,
        book_language: document.getElementById('book_language').value,
        age: document.getElementById('age').value,
        length: document.getElementById('length').value,
        year: document.getElementById('year').value,
        page: page
    };

    if (page === 1) await showLoading();

    try {
        const query = new URLSearchParams(params).toString();
        const resp = await fetch('/api/books?' + query);
        const json = await resp.json();

        hideLoading();
        renderResults(json.books, json.total, json.page, json.total_pages, performSearch);

    } catch (err) {
        hideLoading();
        document.getElementById('results').innerHTML = `<div class="empty-state"><h3>Ошибка</h3></div>`;
    }
}

// ---- Render Results ----
function renderResults(books, total, page, totalPages, searchFn) {
    const container = document.getElementById('results');
    const t = I18N[currentLang];

    if (!books || books.length === 0) {
        container.innerHTML = `<div class="empty-state"><h3>${t.no_books}</h3></div>`;
        return;
    }

    let html = `
        <div class="results-header">
            <h2>📖 ${t.recommendations}</h2>
            <div class="results-count">${t.found_books}: ${total} (стр ${page}/${totalPages})</div>
        </div>
        <div class="results-grid">
    `;

    books.forEach((book, i) => {
        const link = `https://openlibrary.org/search?q=${encodeURIComponent(book.title + ' ' + book.author)}`;
        
        // Render multiple genre badges
        const genreBadges = (book.genres || []).map(g => 
            `<span class="book-genre-badge">${g.icon} ${g.name}</span>`
        ).join(' ');

        html += `
            <div class="book-card" style="animation-delay: ${i * 0.05}s">
                <div class="book-cover-wrap">
                    <img src="${book.cover}" alt="${escapeHtml(book.title)}" class="book-cover"
                         onerror="this.style.display='none'; this.parentElement.querySelector('.book-fallback').style.display='flex';">
                    <div class="book-fallback"><span class="book-letter">${book.title.charAt(0)}</span></div>
                    <div class="book-rating-badge">⭐ ${book.rating}</div>
                    ${book.page_count ? `<div class="book-pages-badge">📄 ${book.page_count} ${currentLang === 'ru' ? 'стр.' : 'pages'}</div>` : ''}
                </div>
                <div class="book-info">
                    <h3 class="book-title-text">${escapeHtml(book.title)}</h3>
                    <p class="book-author-text">✍️ ${escapeHtml(book.author)}</p>
                    <div class="book-genres-list">${genreBadges}</div>
                    <p class="book-desc">${escapeHtml(book.description)}</p>
                    <div class="book-footer">
                        <a href="${link}" target="_blank" rel="noopener" class="btn-read">${t.read_book}</a>
                    </div>
                </div>
            </div>`;
    });

    html += '</div>';
    
    // Pagination UI with info
    if (totalPages > 1) {
        html += `<div class="pagination">
            <button class="page-btn" ${page === 1 ? 'disabled' : ''} onclick="window.scrollTo(0,0); performSearch(${page - 1})">←</button>
            <div class="pagination-info">
                <span data-i18n="page_label">${currentLang === 'ru' ? 'Страница' : 'Page'}</span> ${page} 
                <span data-i18n="of_label">${currentLang === 'ru' ? 'из' : 'of'}</span> ${totalPages}
            </div>
            <button class="page-btn" ${page === totalPages ? 'disabled' : ''} onclick="window.scrollTo(0,0); performSearch(${page + 1})">→</button>
        </div>`;
    }

    container.innerHTML = html;
    if (page === 1) container.scrollIntoView({ behavior: 'smooth' });
}

// ---- Utility ----
function escapeHtml(text) {
    if (!text) return '';
    const d = document.createElement('div');
    d.textContent = text;
    return d.innerHTML;
}

// ---- Init ----
document.addEventListener('DOMContentLoaded', () => {
    // Start with animations ready
    document.querySelectorAll('.json-line').forEach(l => {
        l.style.transition = 'all 0.3s ease';
    });
});
