import {
    $,
    api,
    empty,
    movieCard
} from './common.js';

let page = 1;
let seq = 0;

const limit = 15;
const form = $('filters');

let filters = new URLSearchParams({
    sort: 'desc'
});


// Формирование URL запроса

function catalogURL(currentPage) {
    const params = new URLSearchParams(filters);

    params.set('page', currentPage);
    params.set('limit', limit);

    return `/movies/catalog?${params.toString()}`;
}


// Загрузка фильмов

async function loadPage() {
    const request = ++seq;

    $('prev').disabled = true;
    $('next').disabled = true;

    $('catalogStatus').textContent = 'Загрузка…';

    try {
        const movies = await api(catalogURL(page));

        if (request !== seq) {
            return;
        }

        if (!movies.length) {
            if (page > 1) {
                page--;
                return loadPage();
            }

            empty($('movieList'), 'Фильмы не найдены.');
        }
        else {
            $('movieList').replaceChildren(
                ...movies.map(movieCard)
            );
        }

        $('pageNumber').textContent = `Страница ${page}`;

        $('catalogStatus').textContent =
            `На странице: ${movies.length}`;

        $('prev').disabled = page === 1;
        $('next').disabled = movies.length < limit;

        if (movies.length === limit) {
            const next = await api(catalogURL(page + 1));

            if (request === seq) {
                $('next').disabled = !next.length;
            }
        }
    }
    catch (e) {
        if (request === seq) {
            empty($('movieList'), e.message);

            $('catalogStatus').textContent =
                'Не удалось загрузить каталог';

            $('prev').disabled = page === 1;
        }
    }
}


// Получение жанров из Python

async function loadGenres() {
    try {
        const genres = await api('/genres');

        const container = $('genreFilter');

        container.replaceChildren();

        for (const genre of genres) {
            const label = document.createElement('label');

            const checkbox = document.createElement('input');

            checkbox.type = 'checkbox';
            checkbox.name = 'genre_id';
            checkbox.value = genre.id;

            label.append(
                checkbox,
                document.createTextNode(genre.name)
            );

            container.append(label);
        }

        $('genreFilterStatus').textContent =
            genres.length ? '' : 'Жанров пока нет';
    }
    catch (e) {
        $('genreFilterStatus').textContent = e.message;
    }
}


// Отображение количества выбранных жанров

$('genreFilter').addEventListener('change', () => {
    const selected = new FormData(form).getAll('genre_id');

    $('genreSummary').textContent = selected.length
        ? `Выбрано: ${selected.length}`
        : 'Все жанры';
});


// Отправка фильтров

form.onsubmit = e => {
    e.preventDefault();

    filters = new URLSearchParams();

    for (const [name, value] of new FormData(form)) {
        if (value.trim()) {
            filters.append(name, value);
        }
    }

    $('genreDropdown').open = false;

    page = 1;

    loadPage();
};


// Сброс фильтров

form.onreset = () => {
    filters = new URLSearchParams({
        sort: 'desc'
    });

    $('genreSummary').textContent = 'Все жанры';
    $('genreDropdown').open = false;

    page = 1;

    loadPage();
};


// Закрытие списка при клике за его пределами

document.addEventListener('click', e => {
    if (!$('genreDropdown').contains(e.target)) {
        $('genreDropdown').open = false;
    }
});


// Пагинация

$('prev').onclick = () => {
    if (page > 1) {
        page--;
        loadPage();
    }
};

$('next').onclick = () => {
    page++;
    loadPage();
};


// Первоначальная загрузка

loadPage();
loadGenres();