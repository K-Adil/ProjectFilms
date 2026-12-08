import { $, api, empty, movieCard, query, features } from './common.js';
let page = 1, seq = 0;
const limit = 15;
const form = $('filters');
let filters = { sort: 'desc' };
async function loadPage() {
    const request = ++seq;
    $('prev').disabled = true;
    $('next').disabled = true;
    $('catalogStatus').textContent = 'Загрузка…';
    try {
        const movies = await api(query('/movies/catalog', { ...filters, page, limit }));
        if (request !== seq)
            return;
        if (!movies.length) {
            if (page > 1) {
                page--;
                return loadPage();
            }
            empty($('movieList'), 'Фильмы не найдены.');
        }
        else
            $('movieList').replaceChildren(...movies.map(movieCard));
        $('pageNumber').textContent = `Страница ${page}`;
        $('catalogStatus').textContent = `На странице: ${movies.length}`;
        $('prev').disabled = page === 1;
        $('next').disabled = movies.length < limit;
        if (movies.length === limit) {
            const next = await api(query('/movies/catalog', { ...filters, page: page + 1, limit }));
            if (request === seq)
                $('next').disabled = !next.length;
        }
    }
    catch (e) {
        if (request === seq) {
            empty($('movieList'), e.message);
            $('catalogStatus').textContent = 'Не удалось загрузить каталог';
            $('prev').disabled = page === 1;
        }
    }
}
form.onsubmit = e => {
    e.preventDefault();
    filters = Object.fromEntries([...new FormData(form)].filter(([, v]) => v.trim()));
    page = 1;
    loadPage();
};
form.onreset = () => {
    filters = { sort: 'desc' };
    page = 1;
    loadPage();
};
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
loadPage();

async function loadGenres() {
    if (!features.genres) {
        $('genreFilterStatus').textContent = 'API жанров ещё не подключён';
        return;
    }
    try {
        const genres = await api('/genres');
        for (const genre of genres)
            $('genreFilter').append(new Option(genre.name, genre.id));
        $('genreFilter').disabled = false;
    }
    catch (e) {
        $('genreFilterStatus').textContent = e.message;
    }
}
loadGenres();
