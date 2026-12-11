import { $, api, ready, user, isAdmin, el, poster, mediaURL, empty, toast, query, bindForm, features, futureApi, pendingMessage, genreBadges } from './common.js';
const id = Number(new URLSearchParams(location.search).get('id'));
const player = $('player');
let movie, lastSaved = -1, lastTime = 0, sessionVersion = 0;
for (let i = 1; i <= 10; i++)
    $('ratingSelect').append(new Option(i, i));
async function loadMovie() {
    movie = await api(`/movies/${id}`);
    $('movieTitle').textContent = movie.title;
    $('movieMeta').textContent = [movie.release_year, movie.country, `${movie.duration} мин`].filter(Boolean).join(' · ');
    $('description').textContent = movie.description || 'Описание отсутствует.';
    $('movieScore').textContent = movie.users_ratings ? `★ ${movie.avg} / 10 · ${movie.users_ratings} голосов` : 'Пока нет оценок';
    poster($('detailPoster'), movie.poster_url, movie.title);
    const url = mediaURL(movie.video_url);
    if (url && player.src !== url) {
        player.src = url;
        player.hidden = false;
        $('noVideo').hidden = true;
    }
    document.title = movie.title + ' — ProjectFilms';
    $('movieContent').hidden = false;
    $('movieGenres').replaceChildren();
    if (Array.isArray(movie.genres)) {
        $('movieGenres').append(genreBadges(movie.genres));
    }
    else if (features.genres) {
        try {
            const genres = await api(`/movies/${id}/genres`);
            $('movieGenres').append(genreBadges(genres));
        }
        catch (e) {
            $('movieGenres').textContent = e.message;
        }
    }
}
player.addEventListener('error', () => {
    $('noVideo').hidden = false;
    $('noVideo').textContent = 'Не удалось воспроизвести видео. Проверь прямую ссылку и формат файла.';
});
async function loadComments() {
    try {
        const rows = await futureApi(
            'commentsList',
            `/movies/${id}/comments`
        );

        const list = $('commentsList');

        if (!rows.length) {
            return empty(list, 'Комментариев пока нет.');
        }

        list.replaceChildren(...rows.map(c => {
            const n = el('article', null, 'comment');

            n.append(
                el('strong', c.username),
                el('div', c.created_at, 'muted'),
                el('p', c.text)
            );

            const isOwner = user && user.username === c.username;

            if (isOwner || isAdmin()) {
                const b = el('button', 'Удалить', 'btn danger');

                b.onclick = async () => {
                    if (!confirm('Удалить комментарий?')) {
                        return;
                    }

                    b.disabled = true;

                    try {
                        if (isOwner) {
                            await api(
                                `/movies/${id}/comment/${c.id}`,
                                {
                                    method: 'DELETE',
                                    auth: true
                                }
                            );
                        } else {
                            await api(
                                query('/admin/movies/comment/delete', {
                                    comment_id: c.id
                                }),
                                {
                                    method: 'PATCH',
                                    auth: true
                                }
                            );
                        }

                        await loadComments();

                        toast('Комментарий удалён');
                    }
                    catch (e) {
                        toast(e.message, true);
                    }
                    finally {
                        b.disabled = false;
                    }
                };

                n.append(b);
            }

            return n;
        }));
    }
    catch (e) {
        empty($('commentsList'), e.message);
    }
}
async function loadProgress() {
    const version = ++sessionVersion;
    lastSaved = -1;
    lastTime = 0;
    $('progressLabel').textContent = '';
    $('criticNote').hidden = user?.role !== 'critic';
    if (!user)
        return;
    if (!features.progress) {
        $('progressLabel').textContent = 'История просмотров: API ещё не подключён';
        return;
    }
    try {
        const r = await futureApi('progress', `/me/history/${id}`, { auth: true });
        if (version !== sessionVersion)
            return;
        lastSaved = r.progress ?? -1;
        $('progressLabel').textContent = r.progress == null ? '' : `Просмотрено: ${r.progress}%`;
    }
    catch (e) {
        if (version === sessionVersion)
            toast(e.message, true);
    }
}
async function saveProgress(force = false, manual = false) {
    if (!features.progress) {
        if (manual)
            toast(pendingMessage, true);
        return;
    }
    if (!user || !movie || (!manual && (!Number.isFinite(player.duration) || player.duration <= 0)))
        return;
    const progress = manual ? 100 : Math.min(100, Math.max(0, Math.floor(player.currentTime / player.duration * 100)));
    const version = sessionVersion;
    if (!force && (progress <= lastSaved || Date.now() - lastTime < 10000))
        return;
    lastTime = Date.now();
    try {
        const r = await futureApi('progress', `/me/history/${id}`, { method: 'PUT', auth: true, body: { progress } });
        if (version !== sessionVersion)
            return;
        lastSaved = r.progress;
        $('progressLabel').textContent = `Просмотрено: ${r.progress}%`;
        if (manual)
            toast('Фильм отмечен как просмотренный');
    }
    catch (e) {
        if (version === sessionVersion && force)
            toast(e.message, true);
    }
}
function action(button, path, message) {
    $(button).onclick = async () => {
        const b = $(button);
        b.disabled = true;
        try {
            await api(path, { method: 'PATCH', auth: true });
            toast(message);
        }
        catch (e) {
            toast(e.message, true);
        }
        finally {
            b.disabled = false;
        }
    };
}
if (!Number.isSafeInteger(id) || id < 1) {
    $('movieError').textContent = 'Некорректный ID фильма.';
}
else {
    await ready;
    try {
        await loadMovie();
        await Promise.all([loadComments(), loadProgress()]);
        action('favorite', `/movies/${id}/fav`, 'Добавлено в избранное');
        action('notfavorite', `/movies/${id}/notfav`, 'Отмечено как неинтересное');
        $('watched').onclick = () => saveProgress(true, true);
        bindForm('ratingForm', async (data) => {
            await api(query(`/movies/${id}/rating`, { rating: data.rating }), { method: 'PATCH', auth: true });
            const updated = await api(`/movies/${id}`);
            $('movieScore').textContent = `★ ${updated.avg} / 10 · ${updated.users_ratings} голосов`;
            toast('Оценка сохранена');
        });
        bindForm('commentForm', async (data, f) => {
            const posted = await api(`/movies/${id}/comment`, { method: 'POST', auth: true, body: data });
            f.reset();
            if (features.commentsList) {
                await loadComments();
            }
            else {
                const n = el('article', null, 'comment');
                n.append(el('strong', user.username), el('p', posted.text));
                $('commentsList').append(n);
            }
            toast('Комментарий добавлен');
        });
        player.addEventListener('timeupdate', () => saveProgress());
        player.addEventListener('pause', () => saveProgress(true));
        player.addEventListener('ended', () => saveProgress(true));
        document.addEventListener('authchange', () => {
            loadComments();
            loadProgress();
        });
    }
    catch (e) {
        $('movieError').textContent = e.message;
    }
}
