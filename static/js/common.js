export const $ = id => document.getElementById(id);
export let user = null;
const key = 'projectfilms_token';
export const roleName = role => ({ user: 'Пользователь', critic: 'Критик', admin: 'Администратор', super_admin: 'Супер-администратор' })[role] || role;
export const isAdmin = () => ['admin', 'super_admin'].includes(user?.role);
export const isSuper = () => user?.role === 'super_admin';
export function el(tag, text, cls) {
    const node = document.createElement(tag);
    if (text != null)
        node.textContent = text;
    if (cls)
        node.className = cls;
    return node;
}
let toastTimer;
export function toast(text, bad = false) {
    const n = $('toast');
    n.textContent = text;
    n.hidden = false;
    n.classList.toggle('bad', bad);
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => n.hidden = true, 4500);
}
export async function api(path, { method = 'GET', body, auth = false } = {}) {
    const headers = {};
    const token = sessionStorage.getItem(key);
    if (auth) {
        if (!token)
            throw new Error('Сначала войди в аккаунт');
        headers.Authorization = `Bearer ${token}`;
    }
    if (body !== undefined)
        headers['Content-Type'] = 'application/json';
    const response = await fetch(path, { method, headers, body: body === undefined ? undefined : JSON.stringify(body) });
    const raw = await response.text();
    let data;
    try {
        data = JSON.parse(raw);
    }
    catch {
        data = null;
    }
    if (!response.ok) {
        let detail = data?.detail;
        if (Array.isArray(detail))
            detail = detail.map(x => `${x.loc?.at(-1)}: ${x.msg}`).join('; ');
        if (typeof detail !== 'string')
            detail = null;
        throw Object.assign(new Error(detail || `Ошибка сервера (${response.status})`), { status: response.status });
    }
    return data;
}
export function renderAuth() {
    for (const [sel, show] of [['[data-guest]', !user], ['[data-user]', !!user], ['[data-admin]', isAdmin()], ['[data-super]', isSuper()]])
        document.querySelectorAll(sel).forEach(n => n.hidden = !show);
    const identity = $('identity');
    identity.hidden = !user;
    identity.textContent = user ? `${user.username} · ${roleName(user.role)}` : '';
    document.dispatchEvent(new Event('authchange'));
}
export const ready = (async () => {
    if (sessionStorage.getItem(key)) {
        try {
            user = await api('/profile', { auth: true });
        }
        catch (e) {
            if ([401, 403].includes(e.status))
                sessionStorage.removeItem(key);
            else
                toast('Не удалось проверить сессию: ' + e.message, true);
        }
    }
    renderAuth();
})();
let mode = 'login';
export function openAuth(next = 'login') {
    mode = next;
    const register = mode === 'register';
    $('authTitle').textContent = register ? 'Регистрация' : 'Вход';
    $('authSubmit').textContent = register ? 'Создать аккаунт' : 'Войти';
    $('authSwitch').textContent = register ? 'Уже есть аккаунт? Войти' : 'Нет аккаунта? Зарегистрироваться';
    $('emailWrap').hidden = !register;
    const f = $('authForm');
    f.elements.email.required = register;
    f.elements.password.autocomplete = register ? 'new-password' : 'current-password';
    $('authError').textContent = '';
    if (!$('authDialog').open)
        $('authDialog').showModal();
}
document.addEventListener('click', e => {
    const b = e.target.closest('[data-auth]');
    if (b)
        openAuth(b.dataset.auth);
});
$('authClose').onclick = () => $('authDialog').close();
$('authSwitch').onclick = () => openAuth(mode === 'login' ? 'register' : 'login');
$('authForm').onsubmit = async (e) => {
    e.preventDefault();
    const f = e.currentTarget;
    const body = Object.fromEntries(new FormData(f));
    if (mode === 'login')
        delete body.email;
    const submit = $('authSubmit');
    submit.disabled = true;
    try {
        const result = await api('/' + mode, { method: 'POST', body });
        if (!result?.access_token)
            throw new Error('Сервер не вернул JWT');
        sessionStorage.setItem(key, result.access_token);
        try {
            user = await api('/profile', { auth: true });
        }
        catch (err) {
            sessionStorage.removeItem(key);
            user = null;
            throw err;
        }
        f.reset();
        $('authDialog').close();
        renderAuth();
        toast('Добро пожаловать, ' + user.username);
    }
    catch (err) {
        $('authError').textContent = err.message;
    }
    finally {
        submit.disabled = false;
    }
};
$('logout').onclick = async () => {
    try {
        await api('/logout', { method: 'POST', auth: true });
        toast('Ты вышел из аккаунта');
    }
    catch (e) {
        toast('Локальный выход. Сервер не подтвердил отзыв токена: ' + e.message, true);
    }
    finally {
        sessionStorage.removeItem(key);
        user = null;
        renderAuth();
    }
};
export function mediaURL(value) {
    if (!value)
        return null;
    try {
        const u = new URL(value, location.origin);
        return ['http:', 'https:'].includes(u.protocol) ? u.href : null;
    }
    catch {
        return null;
    }
}
export function poster(node, value, title) {
    node.replaceChildren(el('span', '▶'));
    const url = mediaURL(value);
    if (url) {
        const img = el('img');
        img.alt = title || 'Постер';
        img.loading = 'lazy';
        img.onerror = () => img.remove();
        img.src = url;
        node.append(img);
    }
}
export function movieCard(movie) {
    const a = el('a', null, 'movie-card');
    a.href = '/movie?id=' + encodeURIComponent(movie.id);
    const p = el('div', null, 'poster');
    poster(p, movie.poster_url, movie.title);
    a.append(p, el('h3', movie.title), el('p', [movie.release_year, movie.country].filter(Boolean).join(' · ')));
    if (Array.isArray(movie.genres))
        a.append(genreBadges(movie.genres));
    if (movie.progress != null)
        a.append(el('p', `Просмотрено: ${movie.progress}%`));
    return a;
}
export function empty(node, text) {
    node.replaceChildren(el('div', text, 'empty'));
}
export function query(path, params) {
    return path + '?' + new URLSearchParams(params);
}
export function bindForm(id, handler) {
    $(id).addEventListener('submit', async (e) => {
        e.preventDefault();
        const f = e.currentTarget;
        const b = f.querySelector('button[type=submit],button:not([type])');
        if (b)
            b.disabled = true;
        try {
            await handler(Object.fromEntries(new FormData(f)), f);
        }
        catch (err) {
            toast(err.message, true);
        }
        finally {
            if (b)
                b.disabled = false;
        }
    });
}
// Включай функции по одной после реализации соответствующего API в своём FastAPI.
export const features = {
    genres: false, // GET /genres, GET /movies/{id}/genres, catalog genre_id
    genreWrite: false, // genre CRUD and genre_ids in movie insert
    commentsList: false, // GET /movies/{id}/comments
    favorites: false, // GET /me/favorites
    notfavorites: false, // GET /me/notfavorites
    watched: false, // GET /me/watched
    history: false, // GET /me/history
    progress: false, // GET и PUT /me/history/{id}
    usersList: false, // GET /admin/users/list
    adminComments: false, // GET /admin/comments/list
    stats: false, // GET /admin/stats
    editMovie: false, // PATCH /admin/movies/{id}/edit
    criticRole: false // Когда ChangeRole начнёт принимать critic и рейтинг будет учитывать вес
};
export const pendingMessage = 'Интерфейс готов. Для этой функции ещё нужно реализовать API в FastAPI.';
export async function futureApi(feature, path, options) {
    if (!features[feature])
        throw new Error(pendingMessage);
    return api(path, options);
}

export function genreBadges(genres) {
    const box = el('div', null, 'genre-list');
    for (const genre of genres) {
        const name = typeof genre === 'string' ? genre : genre.name;
        if (name) box.append(el('span', name, 'genre-chip'));
    }
    return box;
}
