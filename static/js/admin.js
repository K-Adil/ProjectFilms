import {
    $,
    api,
    ready,
    user,
    isAdmin,
    isSuper,
    roleName,
    el,
    empty,
    toast,
    query,
    bindForm,
    features,
    futureApi
} from './common.js';


// НАСТРОЙКИ ПОИСКА

const searchConfig = {
    users: {
        form: 'userSearchForm',
        status: 'userSearchStatus',
        list: '/admin/users/list',
        search: '/admin/users/search'
    },

    userlogs: {
        form: 'userLogSearchForm',
        status: 'userLogSearchStatus',
        list: '/admin/users/watchlogs',
        search: '/admin/users/watchlogs/search'
    },

    adminlogs: {
        form: 'adminLogSearchForm',
        status: 'adminLogSearchStatus',
        list: '/admin/users/adminwatchlogs',
        search: '/admin/users/adminwatchlogs/search'
    }
};


const searchParams = {
    users: new URLSearchParams(),
    userlogs: new URLSearchParams(),
    adminlogs: new URLSearchParams()
};


let tab = 'movies';
let page = 1;
let epoch = 0;

const limit = 15;


// СОЗДАНИЕ ТАБЛИЦЫ

function table(target, rows, columns, actions) {

    if (!rows.length) {
        return empty($(target), 'Нет записей.');
    }

    const t = el('table');
    const head = el('thead');
    const tr = el('tr');

    for (const [, label] of columns) {
        tr.append(el('th', label));
    }

    if (actions) {
        tr.append(el('th', 'Действия'));
    }

    head.append(tr);
    t.append(head);

    const body = el('tbody');

    for (const r of rows) {

        const row = el('tr');

        for (const [key] of columns) {

            const value = typeof r[key] === 'boolean'
                ? (r[key] ? 'Да' : 'Нет')
                : (r[key] ?? '—');

            row.append(el('td', value));
        }

        if (actions) {

            const td = el('td');

            td.append(...actions(r));

            row.append(td);
        }

        body.append(row);
    }

    t.append(body);

    $(target).replaceChildren(t);
}


// СОЗДАНИЕ КНОПКИ

function button(label, handler, cls = 'ghost') {

    const b = el('button', label, 'btn ' + cls);

    b.onclick = async () => {

        b.disabled = true;

        try {
            await handler();
        }
        catch (e) {
            toast(e.message, true);
        }
        finally {
            b.disabled = false;
        }
    };

    return b;
}


// СТАТИСТИКА

async function stats() {

    try {

        const r = await api('/admin/stats', {
            method: 'GET',
            auth: true
        });

        const labels = {
            movies: 'Фильмы',
            users: 'Пользователи',
            comments: 'Комментарии',
            ratings: 'Оценки',
            blocked: 'Заблокированы',
            views: 'Просмотры'
        };

        $('stats').replaceChildren(

            ...Object.entries(labels).map(([key, label]) => {

                const n = el('div', null, 'stat');

                n.append(
                    el('strong', r[key] ?? '—'),
                    el('span', label, 'muted')
                );

                return n;
            })
        );
    }

    catch (e) {

        empty($('stats'), e.message);

        console.error('Ошибка статистики:', e);
    }
}


// ФОРМА СОЗДАНИЯ И РЕДАКТИРОВАНИЯ ФИЛЬМА

let genreFormVersion = 0;


async function movieForm(movie = null) {

    const f = $('movieForm');

    f.reset();

    const fields = [
        'id',
        'title',
        'description',
        'release_year',
        'country',
        'duration',
        'poster_url',
        'video_url'
    ];

    for (const field of fields) {

        f.elements[field].value = movie?.[field] ?? '';
    }

    $('movieFormTitle').textContent = movie
        ? 'Редактировать фильм'
        : 'Новый фильм';

    f.hidden = false;

    f.scrollIntoView({
        block: 'nearest'
    });

    const version = ++genreFormVersion;

    $('movieGenreChoices').replaceChildren();

    $('movieGenreField').disabled = true;

    $('movieGenreStatus').textContent =
        'API жанров ещё не подключён';

    if (!features.genres || !features.genreWrite) {
        return;
    }

    $('movieGenreStatus').textContent = 'Загрузка…';

    try {

        const genres = await api('/genres');

        const selected = movie
            ? await api(`/movies/${movie.id}/genres`)
            : [];

        if (version !== genreFormVersion || !isAdmin()) {
            return;
        }

        const ids = new Set(
            selected.map(g => Number(g.id))
        );

        for (const g of genres) {

            const label = el('label', null, 'genre-choice');

            const input = el('input');

            input.type = 'checkbox';
            input.name = 'genre_ids';
            input.value = g.id;
            input.checked = ids.has(Number(g.id));

            label.append(
                input,
                el('span', g.name)
            );

            $('movieGenreChoices').append(label);
        }

        $('movieGenreField').disabled = false;

        $('movieGenreStatus').textContent =
            'Можно выбрать несколько жанров';
    }

    catch (e) {

        if (version === genreFormVersion) {

            $('movieGenreStatus').textContent = e.message;
        }
    }
}


// УДАЛЕНИЕ ФИЛЬМА

async function deleteMovie(id) {

    if (!confirm(`Удалить фильм #${id}?`)) {
        return;
    }

    await api(`/admin/movies/${id}/delete`, {
        method: 'PATCH',
        auth: true
    });

    toast('Фильм удалён');

    await refresh();
}


// ФОРМИРОВАНИЕ URL ПОИСКА

function searchPath(section) {

    const config = searchConfig[section];

    const params = searchParams[section].toString();

    if (params) {
        return `${config.search}?${params}`;
    }

    return config.list;
}


// ОБРАБОТКА ФОРМ ПОИСКА

function bindSearch(section) {

    const form = $(searchConfig[section].form);

    form.addEventListener('submit', event => {

        event.preventDefault();

        const params = new URLSearchParams();

        for (const [name, value] of new FormData(form)) {

            const text = value.trim();

            if (text) {
                params.set(name, text);
            }
        }

        searchParams[section] = params;

        loadTab();
    });


    form.addEventListener('reset', () => {

        searchParams[section] = new URLSearchParams();

        if (tab === section) {
            loadTab();
        }
    });
}


// СТАТУС ПОИСКА

function searchStatus(section, text) {

    const config = searchConfig[section];

    if (config) {

        $(config.status).textContent = text;
    }
}


// ПОЛУЧЕНИЕ РЕЗУЛЬТАТОВ ПОИСКА

async function searchRows(section) {

    const rows = await api(searchPath(section), {
        method: 'GET',
        auth: true
    });

    if (!Array.isArray(rows)) {

        throw new Error(
            'Сервер должен вернуть список записей'
        );
    }

    return rows;
}


// ЗАГРУЗКА ВКЛАДОК

async function loadTab() {

    const n = ++epoch;

    const section = tab;

    if (!isAdmin()) {
        return;
    }

    if (section === 'adminlogs' && !isSuper()) {
        return;
    }

    const target = {
        movies: 'adminMovies',
        genres: 'adminGenres',
        users: 'adminUsers',
        comments: 'adminComments',
        reports: 'adminReports',
        userlogs: 'userLogs',
        adminlogs: 'adminLogs'
    }[section];

    if (!target) {
        return;
    }

    empty($(target), 'Загрузка…');

    searchStatus(section, 'Загрузка…');

    try {

        let rows;


        // ФИЛЬМЫ

        if (section === 'movies') {

            rows = await api(
                query('/movies/catalog', {
                    page,
                    limit,
                    sort: 'desc'
                })
            );

            if (n !== epoch) {
                return;
            }

            if (!rows.length && page > 1) {

                page--;

                return loadTab();
            }

            table(target, rows, [
                ['id', 'ID'],
                ['title', 'Название'],
                ['release_year', 'Год'],
                ['country', 'Страна']
            ], r => [

                button('Изменить', async () => {

                    const movie = await api(`/movies/${r.id}`);

                    await movieForm(movie);
                }),

                button(
                    'Удалить',
                    () => deleteMovie(r.id),
                    'danger'
                )
            ]);

            $('adminPage').textContent = `Страница ${page}`;

            $('adminPrev').disabled = page === 1;

            $('adminNext').disabled = rows.length < limit;
        }


        // ЖАНРЫ

        else if (section === 'genres') {

            rows = await futureApi('genres', '/genres');

            if (n !== epoch) {
                return;
            }

            table(target, rows, [
                ['id', 'ID'],
                ['name', 'Жанр']
            ], features.genreWrite ? r => [

                button('Изменить', async () => {

                    const name = prompt(
                        'Название жанра',
                        r.name
                    )?.trim();

                    if (!name) {
                        return;
                    }

                    await api(`/admin/genres/${r.id}/edit`, {
                        method: 'PUT',
                        body: {name},
                        auth: true
                    });

                    await loadTab();
                }),

                button('Удалить', async () => {

                    if (!confirm(`Удалить жанр «${r.name}»?`)) {
                        return;
                    }

                    await api(`/admin/genres/${r.id}/delete`, {
                        method: 'DELETE',
                        auth: true
                    });

                    await loadTab();

                }, 'danger')

            ] : null);
        }


        // ПОЛЬЗОВАТЕЛИ

        else if (section === 'users') {

            rows = await searchRows('users');

            if (n !== epoch) {
                return;
            }

            table(target, rows, [
                ['id', 'ID'],
                ['username', 'Имя'],
                ['email', 'Почта'],
                ['role', 'Роль'],
                ['created_at', 'Дата регистрации'],
                ['ban', 'Бан']
            ], r => {

                const buttons = [];

                if (
                    r.id !== user.user_id &&
                    r.role !== 'super_admin' &&
                    (isSuper() || r.role !== 'admin')
                ) {

                    if (r.ban) {

                        buttons.push(
                            button(
                                'Разбанить',
                                () => unban(r.id)
                            )
                        );
                    }

                    else {

                        buttons.push(
                            button(
                                'Бан',
                                () => ban(r.id),
                                'danger'
                            )
                        );
                    }
                }

                if (
                    isSuper() &&
                    r.id !== user.user_id &&
                    r.role !== 'super_admin'
                ) {

                    buttons.push(

                        button('Роль', async () => {

                            $('roleForm').elements.id.value = r.id;

                            $('roleForm').elements.role.value = r.role;

                            $('roleForm').scrollIntoView({
                                block: 'nearest'
                            });
                        })
                    );
                }

                return buttons;
            });
        }


        // КОММЕНТАРИИ

        else if (section === 'comments') {

            rows = await futureApi(
                'adminComments',
                '/admin/comments/list',
                {auth: true}
            );

            if (n !== epoch) {
                return;
            }

            table(target, rows, [
                ['id', 'ID'],
                ['username', 'Автор'],
                ['movie_title', 'Фильм'],
                ['text', 'Текст'],
                ['created_at', 'Дата']
            ], r => [

                button(
                    'Удалить',
                    () => deleteComment(r.id),
                    'danger'
                )
            ]);
        }
        // ЖАЛОБЫ

else if (section === 'reports') {

    rows = await api('/admin/comments/report', {
        method: 'GET',
        auth: true
    });

    if (n !== epoch) {
        return;
    }

    table(target, rows, [

        ['id', 'ID жалобы'],
        ['user_id', 'ID отправителя'],
        ['username', 'Отправитель'],
        ['comment_id', 'ID комментария'],
        ['comment_text', 'Комментарий'],
        ['author_id', 'ID автора'],
        ['author_username', 'Автор'],
        ['movie_id', 'ID фильма']

    ], r => [

        button('Открыть фильм', () => {

            window.location.href =
                `/movie?id=${r.movie_id}`;

        }),

        button(
            'Удалить комментарий',
            () => deleteComment(r.comment_id),
            'danger'
        )

    ]);
}

        // ЛОГИ ПОЛЬЗОВАТЕЛЕЙ

        else if (section === 'userlogs') {

            rows = await searchRows('userlogs');

            if (n !== epoch) {
                return;
            }

            table(target, rows, [
                ['user_id', 'User ID'],
                ['action', 'Действие'],
                ['target_type', 'Тип'],
                ['created_at', 'Дата']
            ]);
        }


        // ЛОГИ АДМИНИСТРАТОРОВ

        else if (section === 'adminlogs') {

            rows = await searchRows('adminlogs');

            if (n !== epoch) {
                return;
            }

            table(target, rows, [
                ['admin_id', 'Admin ID'],
                ['action', 'Действие'],
                ['target_type', 'Тип'],
                ['target_id', 'Цель ID'],
                ['created_at', 'Дата']
            ]);
        }


        // КОЛИЧЕСТВО НАЙДЕННЫХ ЗАПИСЕЙ

        if (searchConfig[section]) {

            searchStatus(
                section,
                rows.length
                    ? `Записей: ${rows.length}`
                    : 'Ничего не найдено'
            );
        }
    }

    catch (e) {

        if (n === epoch) {

            empty($(target), e.message);

            searchStatus(
                section,
                'Не удалось загрузить записи'
            );
        }
    }
}


// ОБНОВЛЕНИЕ АДМИНКИ

async function refresh() {

    await Promise.all([
        stats(),
        loadTab()
    ]);
}


// ПЕРЕКЛЮЧЕНИЕ ВКЛАДОК

function showTab(next) {

    if (!isAdmin()) {
        return;
    }

    if (
        ['newadmin', 'adminlogs'].includes(next) &&
        !isSuper()
    ) {
        return;
    }

    tab = next;

    document.querySelectorAll('[data-panel]').forEach(n => {

        n.hidden = n.dataset.panel !== tab;
    });

    document.querySelectorAll('[data-tab]').forEach(n => {

        n.classList.toggle(
            'active',
            n.dataset.tab === tab
        );
    });

    loadTab();
}


// ОТОБРАЖЕНИЕ ПАНЕЛИ В ЗАВИСИМОСТИ ОТ РОЛИ

function gate() {

    epoch++;

    $('adminGate').hidden = isAdmin();

    $('adminPanel').hidden = !isAdmin();

    $('adminIdentity').textContent = isAdmin()
        ? `${user.username} · ${roleName(user.role)}`
        : '';

    if (isAdmin()) {

        if (
            !isSuper() &&
            ['newadmin', 'adminlogs'].includes(tab)
        ) {
            showTab('movies');
        }

        refresh();
    }

    else {

        const ids = [
            'adminMovies',
            'adminGenres',
            'adminUsers',
            'adminComments',
            'adminReports',
            'userLogs',
            'adminLogs',
            'stats'
        ];

        for (const id of ids) {

            $(id).replaceChildren();
        }

        $('movieForm').reset();

        $('movieForm').hidden = true;

        $('newAdminForm').reset();

        for (const section of Object.keys(searchConfig)) {

            $(searchConfig[section].form).reset();

            searchStatus(section, '');
        }
    }
}


// БАН ПОЛЬЗОВАТЕЛЯ

async function ban(id) {

    if (!confirm(`Заблокировать пользователя #${id}?`)) {
        return;
    }

    await api(`/admin/users/${id}/ban`, {
        method: 'PATCH',
        auth: true
    });

    toast('Пользователь заблокирован');

    await refresh();
}


// РАЗБАН ПОЛЬЗОВАТЕЛЯ

async function unban(id) {

    if (!confirm(`Разблокировать пользователя #${id}?`)) {
        return;
    }

    const result = await api(`/admin/users/${id}/unban`, {
        method: 'PATCH',
        auth: true
    });

    toast(result.message);

    await refresh();
}


// УДАЛЕНИЕ КОММЕНТАРИЯ

async function deleteComment(id) {

    if (!confirm(`Удалить комментарий #${id}?`)) {
        return;
    }

    await api(
        query('/admin/movies/comment/delete', {
            comment_id: id
        }),
        {
            method: 'DELETE',
            auth: true
        }
    );

    toast('Комментарий удалён');

    await refresh();
}


// ОБРАБОТЧИКИ КНОПОК

$('adminTabs').onclick = e => {

    const b = e.target.closest('[data-tab]');

    if (b) {

        showTab(b.dataset.tab);
    }
};


$('refreshAdmin').onclick = refresh;


$('adminPrev').onclick = () => {

    if (page > 1) {

        page--;

        loadTab();
    }
};


$('adminNext').onclick = () => {

    page++;

    loadTab();
};


$('addMovie').onclick = () => movieForm();


$('cancelMovie').onclick = () => {

    $('movieForm').hidden = true;
};


// СОХРАНЕНИЕ ФИЛЬМА

bindForm('movieForm', async (data, f) => {

    const id = data.id;

    delete data.id;

    delete data.genre_ids;

    const genreIds = !$('movieGenreField').disabled

        ? new FormData(f)
            .getAll('genre_ids')
            .map(Number)

        : null;

    if (
        features.genres &&
        features.genreWrite &&
        genreIds === null
    ) {

        throw new Error(
            'Дождись загрузки жанров или открой форму заново'
        );
    }

    data.release_year = Number(data.release_year);

    data.duration = Number(data.duration);

    if (genreIds !== null) {

        data.genre_ids = genreIds;
    }

    if (id) {

        await futureApi(
            'editMovie',
            `/admin/movies/${id}/edit`,
            {
                method: 'PATCH',
                body: data,
                auth: true
            }
        );
    }

    else {

        await api('/admin/movies/insert', {
            method: 'POST',
            body: data,
            auth: true
        });
    }

    f.hidden = true;

    f.reset();

    toast('Фильм сохранён');

    await refresh();
});


// ФОРМА БАНА

bindForm('banForm', async (data, f) => {

    await ban(data.id);
});


// ФОРМА УДАЛЕНИЯ КОММЕНТАРИЯ

bindForm('deleteCommentForm', async (data, f) => {

    await deleteComment(data.id);
});


// ИЗМЕНЕНИЕ РОЛИ

bindForm('roleForm', async (data, f) => {

    await api(

        query(`/admin/users/${data.id}/chande_role`, {
            role: data.role
        }),

        {
            method: 'PATCH',
            auth: true
        }
    );

    toast('Роль изменена');

    f.reset();

    await refresh();
});


// СОЗДАНИЕ АДМИНИСТРАТОРА

bindForm('newAdminForm', async (data, f) => {

    const r = await api('/admin/users/create', {
        method: 'PATCH',
        body: data,
        auth: true
    });

    toast(`Администратор создан: ${r.username}`);

    f.reset();

    await stats();
});


// СОЗДАНИЕ ЖАНРА

$('roleForm').elements.role
    .querySelector('[value=critic]')
    .disabled = !features.criticRole;


$('genreForm').querySelector('button').disabled =
    !features.genres || !features.genreWrite;


bindForm('genreForm', async (data, f) => {

    await futureApi(
        'genreWrite',
        '/admin/genres/insert',
        {
            method: 'POST',
            body: {
                name: data.name.trim()
            },
            auth: true
        }
    );

    f.reset();

    toast('Жанр добавлен');

    await loadTab();
});


// ПОДКЛЮЧЕНИЕ ВСЕХ ФОРМ ПОИСКА

for (const section of Object.keys(searchConfig)) {

    bindSearch(section);
}


// ЗАПУСК АДМИНКИ

await ready;

gate();

document.addEventListener('authchange', gate);