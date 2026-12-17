import { $, api, ready, user, isAdmin, isSuper, roleName, el, empty, toast, query, bindForm, features, futureApi } from './common.js';
let tab = 'movies', page = 1, epoch = 0;
const limit = 15;
function table(target, rows, columns, actions) {
    if (!rows.length)
        return empty($(target), 'Нет записей.');
    const t = el('table'), head = el('thead'), tr = el('tr');
    for (const [, label] of columns)
        tr.append(el('th', label));
    if (actions)
        tr.append(el('th', 'Действия'));
    head.append(tr);
    t.append(head);
    const body = el('tbody');
    for (const r of rows) {
        const row = el('tr');
        for (const [key] of columns)
            row.append(el('td', typeof r[key] === 'boolean' ? (r[key] ? 'Да' : 'Нет') : (r[key] ?? '—')));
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
let genreFormVersion = 0;
async function movieForm(movie = null) {
    const f = $('movieForm');
    f.reset();
    for (const field of ['id', 'title', 'description', 'release_year', 'country', 'duration', 'poster_url', 'video_url'])
        f.elements[field].value = movie?.[field] ?? '';
    $('movieFormTitle').textContent = movie ? 'Редактировать фильм' : 'Новый фильм';
    f.hidden = false;
    f.scrollIntoView({ block: 'nearest' });
    const version = ++genreFormVersion;
    $('movieGenreChoices').replaceChildren();
    $('movieGenreField').disabled = true;
    $('movieGenreStatus').textContent = 'API жанров ещё не подключён';
    if (!features.genres || !features.genreWrite) return;
    $('movieGenreStatus').textContent = 'Загрузка…';
    try {
        const genres = await api('/genres');
        const selected = movie ? await api(`/movies/${movie.id}/genres`) : [];
        if (version !== genreFormVersion || !isAdmin()) return;
        const ids = new Set(selected.map(g => Number(g.id)));
        for (const g of genres) {
            const label = el('label', null, 'genre-choice');
            const input = el('input');
            input.type = 'checkbox';
            input.name = 'genre_ids';
            input.value = g.id;
            input.checked = ids.has(Number(g.id));
            label.append(input, el('span', g.name));
            $('movieGenreChoices').append(label);
        }
        $('movieGenreField').disabled = false;
        $('movieGenreStatus').textContent = 'Можно выбрать несколько жанров';
    }
    catch (e) {
        if (version === genreFormVersion) $('movieGenreStatus').textContent = e.message;
    }
}
async function deleteMovie(id) {
    if (!confirm(`Удалить фильм #${id}?`))
        return;
    await api(`/admin/movies/${id}/delete`, { method: 'PATCH', auth: true });
    toast('Фильм удалён');
    await refresh();
}
async function loadTab() {
    const n = ++epoch;
    if (!isAdmin())
        return;
    const target = { movies: 'adminMovies', genres: 'adminGenres', users: 'adminUsers', comments: 'adminComments', userlogs: 'userLogs', adminlogs: 'adminLogs' }[tab];
    if (!target)
        return;
    empty($(target), 'Загрузка…');
    try {
        let rows;
        if (tab === 'movies') {
            rows = await api(query('/movies/catalog', { page, limit, sort: 'desc' }));
            if (n !== epoch)
                return;
            if (!rows.length && page > 1) {
                page--;
                return loadTab();
            }
            table(target, rows, [['id', 'ID'], ['title', 'Название'], ['release_year', 'Год'], ['country', 'Страна']], r => [button('Изменить', async () => movieForm(await api(`/movies/${r.id}`))), button('Удалить', () => deleteMovie(r.id), 'danger')]);
            $('adminPage').textContent = `Страница ${page}`;
            $('adminPrev').disabled = page === 1;
            $('adminNext').disabled = rows.length < limit;
        }
        else if (tab === 'genres') {
            rows = await futureApi('genres', '/genres');
            if (n !== epoch) return;
            table(target, rows, [['id', 'ID'], ['name', 'Жанр']], features.genreWrite ? r => [
                button('Изменить', async () => {
                    const name = prompt('Название жанра', r.name)?.trim();
                    if (!name) return;
                    await api(`/admin/genres/${r.id}/edit`, { method: 'PATCH', body: { name }, auth: true });
                    await loadTab();
                }),
                button('Удалить', async () => {
                    if (!confirm(`Удалить жанр «${r.name}»?`)) return;
                    await api(`/admin/genres/${r.id}/delete`, { method: 'DELETE', auth: true });
                    await loadTab();
                }, 'danger')
            ] : null);
        }
        else if (tab === 'users') {
            rows = await futureApi(
                'usersList',
                '/admin/users/list',
                { auth: true }
            );

            if (n !== epoch)
                return;

            table(target, rows, [
                ['id', 'ID'],
                ['username', 'Имя'],
                ['email', 'Почта'],
                ['role', 'Роль'],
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
                            button('Разбанить', () => unban(r.id))
                        );
                    }
                    else {
                        buttons.push(
                            button('Бан', () => ban(r.id), 'danger')
                        );
                    }
                }

                if (
                    isSuper() &&
                    r.id !== user.user_id &&
                    r.role !== 'super_admin'
                ) {
                    buttons.push(button('Роль', async () => {
                        $('roleForm').elements.id.value = r.id;
                        $('roleForm').elements.role.value = r.role;

                        $('roleForm').scrollIntoView({
                            block: 'nearest'
                        });
                    }));
                }

                return buttons;
            });
        }
        else if (tab === 'comments') {
            rows = await futureApi('adminComments', '/admin/comments/list', { auth: true });
            if (n !== epoch)
                return;
            table(target, rows, [['id', 'ID'], ['username', 'Автор'], ['movie_title', 'Фильм'], ['text', 'Текст'], ['created_at', 'Дата']], r => [button('Удалить', () => deleteComment(r.id), 'danger')]);
        }
        else {
            const admin = tab === 'adminlogs';
            rows = await api(admin ? '/admin/users/adminwatchlogs' : '/admin/users/watchlogs', { auth: true });
            if (n !== epoch)
                return;
            table(target, rows, admin ? [['admin_id', 'Admin ID'], ['action', 'Действие'], ['target_type', 'Тип'], ['target_id', 'Цель ID'], ['created_at', 'Дата']] : [['user_id', 'User ID'], ['action', 'Действие'], ['target_type', 'Тип'], ['created_at', 'Дата']]);
        }
    }
    catch (e) {
        if (n === epoch)
            empty($(target), e.message);
    }
}
async function refresh() {
    await Promise.all([stats(), loadTab()]);
}
function showTab(next) {
    tab = next;
    document.querySelectorAll('[data-panel]').forEach(n => n.hidden = n.dataset.panel !== tab);
    document.querySelectorAll('[data-tab]').forEach(n => n.classList.toggle('active', n.dataset.tab === tab));
    loadTab();
}
function gate() {
    epoch++;
    $('adminGate').hidden = isAdmin();
    $('adminPanel').hidden = !isAdmin();
    $('adminIdentity').textContent = isAdmin() ? `${user.username} · ${roleName(user.role)}` : '';
    if (isAdmin()) {
        if (!isSuper() && ['newadmin', 'adminlogs'].includes(tab))
            showTab('movies');
        refresh();
    }
    else {
        for (const id of ['adminMovies', 'adminGenres', 'adminUsers', 'adminComments', 'userLogs', 'adminLogs', 'stats'])
            $(id).replaceChildren();
        $('movieForm').reset();
        $('movieForm').hidden = true;
        $('newAdminForm').reset();
    }
}
async function ban(id) {
    if (!confirm(`Заблокировать пользователя #${id}?`))
        return;
    await api(`/admin/users/${id}/ban`, { method: 'PATCH', auth: true });
    toast('Пользователь заблокирован');
    await refresh();
}
async function unban(id) {
    if (!confirm(`Разблокировать пользователя #${id}?`))
        return;

    const result = await api(`/admin/users/${id}/unban`, {
        method: 'PATCH',
        auth: true
    });

    toast(result.message);

    await refresh();
}
async function deleteComment(id) {
    if (!confirm(`Удалить комментарий #${id}?`))
        return;
    await api(query('/admin/movies/comment/delete', { comment_id: id }), { method: 'PATCH', auth: true });
    toast('Комментарий удалён');
    await refresh();
}
$('adminTabs').onclick = e => {
    const b = e.target.closest('[data-tab]');
    if (b)
        showTab(b.dataset.tab);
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
$('cancelMovie').onclick = () => $('movieForm').hidden = true;
bindForm('movieForm', async (data, f) => {
    const id = data.id;
    delete data.id;
    delete data.genre_ids;
    const genreIds = ! $('movieGenreField').disabled
        ? new FormData(f).getAll('genre_ids').map(Number)
        : null;
    if (features.genres && features.genreWrite && genreIds === null)
        throw new Error('Дождись загрузки жанров или открой форму заново');
    data.release_year = Number(data.release_year);
    data.duration = Number(data.duration);
    if (id) {
        await futureApi('editMovie', `/admin/movies/${id}/edit`, { method: 'PATCH', body: data, auth: true });
    }
    else {
        if (genreIds !== null) data.genre_ids = genreIds;
        await api('/admin/movies/insert', { method: 'POST', body: data, auth: true });
    }
    if (id && genreIds !== null) {
        await api(`/admin/movies/${id}/genres`, { method: 'PUT', body: { genre_ids: genreIds }, auth: true });
    }
    f.hidden = true;
    f.reset();
    toast('Фильм сохранён');
    await refresh();
});
bindForm('banForm', async (data, f) => {
    await ban(data.id);
});
bindForm('deleteCommentForm', async (data, f) => {
    await deleteComment(data.id);
});
bindForm('roleForm', async (data, f) => {
    await api(query(`/admin/users/${data.id}/chande_role`, { role: data.role }), { method: 'PATCH', auth: true });
    toast('Роль изменена');
    f.reset();
    await refresh();
});
bindForm('newAdminForm', async (data, f) => {
    const r = await api('/admin/users/create', { method: 'PATCH', body: data, auth: true });
    toast(`Администратор создан: ${r.username}`);
    f.reset();
    await stats();
});
$('roleForm').elements.role.querySelector('[value=critic]').disabled = !features.criticRole;
$('genreForm').querySelector('button').disabled = !features.genres || !features.genreWrite;
bindForm('genreForm', async (data, f) => {
    await futureApi('genreWrite', '/admin/genres/insert', { method: 'POST', body: { name: data.name.trim() }, auth: true });
    f.reset();
    toast('Жанр добавлен');
    await loadTab();
});
await ready;
gate();
document.addEventListener('authchange', gate);
