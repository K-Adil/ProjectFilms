import {
    $,
    api,
    ready,
    user,
    isAdmin,
    el,
    poster,
    mediaURL,
    empty,
    toast,
    query,
    bindForm,
    features,
    futureApi,
    pendingMessage,
    genreBadges
} from './common.js';

const id = Number(
    new URLSearchParams(location.search).get('id')
);

const player = $('player');

let movie;
let lastSaved = -1;
let lastTime = 0;
let sessionVersion = 0;


// Оценки от 1 до 10

for (let i = 1; i <= 10; i++) {
    $('ratingSelect').append(new Option(i, i));
}


// Загрузка фильма

async function loadMovie() {
    movie = await api(`/movies/${id}`);

    $('movieTitle').textContent = movie.title;

    $('movieMeta').textContent = [
        movie.release_year,
        movie.country,
        `${movie.duration} мин`
    ].filter(Boolean).join(' · ');

    $('description').textContent =
        movie.description || 'Описание отсутствует.';

    $('movieScore').textContent = movie.users_ratings
        ? `★ ${movie.avg} / 10 · ${movie.users_ratings} голосов`
        : 'Пока нет оценок';

    poster(
        $('detailPoster'),
        movie.poster_url,
        movie.title
    );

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
        $('movieGenres').append(
            genreBadges(movie.genres)
        );
    }
    else if (features.genres) {
        try {
            const genres = await api(
                `/movies/${id}/genres`
            );

            $('movieGenres').append(
                genreBadges(genres)
            );
        }
        catch (e) {
            $('movieGenres').textContent = e.message;
        }
    }
}


// Обработка ошибки видеоплеера

player.addEventListener('error', () => {
    $('noVideo').hidden = false;

    $('noVideo').textContent =
        'Не удалось воспроизвести видео. Проверь прямую ссылку и формат файла.';
});

function createCommentReactions(commentId) {
    const template = $('reactionTemplate');

    const box = template.content
        .firstElementChild.cloneNode(true);

    const likeButton = box.querySelector('.like-btn');
    const dislikeButton = box.querySelector('.dislike-btn');
    const removeButton = box.querySelector('.remove-reaction');

    const likesCount = box.querySelector('.likes-count');
    const dislikesCount = box.querySelector('.dislikes-count');

    const path = `/comments/${commentId}/reaction`;

    removeButton.hidden = !user;


    // Получение количества реакций

    async function loadReactions() {
        try {
            const data = await api(path);

            likesCount.textContent = data.likes;
            dislikesCount.textContent = data.dislikes;
        }
        catch (e) {
            likesCount.textContent = '—';
            dislikesCount.textContent = '—';

            console.error(e);
        }
    }


    // Блокировка кнопок во время запроса

    function setDisabled(value) {
        likeButton.disabled = value;
        dislikeButton.disabled = value;
        removeButton.disabled = value;
    }


    // Отображение выбранной реакции

    function showSelected(reaction) {
        likeButton.classList.toggle(
            'active', reaction === 1
        );

        dislikeButton.classList.toggle(
            'active', reaction === -1
        );
    }


    // Добавление или изменение реакции

    async function putReaction(reaction) {
        if (!user) {
            toast('Сначала войди в аккаунт', true);
            return;
        }

        setDisabled(true);

        try {
            const result = await api(path, {
                method: 'PUT',
                auth: true,
                body: {
                    reaction: reaction
                }
            });

            showSelected(reaction);

            await loadReactions();

            toast(result.message);
        }
        catch (e) {
            toast(e.message, true);
        }
        finally {
            setDisabled(false);
        }
    }


    // Удаление реакции

    async function deleteReaction() {
        if (!user) {
            return;
        }

        setDisabled(true);

        try {
            const result = await api(path, {
                method: 'DELETE',
                auth: true
            });

            showSelected(0);

            await loadReactions();

            toast(result.message);
        }
        catch (e) {
            toast(e.message, true);
        }
        finally {
            setDisabled(false);
        }
    }


    // Обработчики кнопок

    likeButton.onclick = () => putReaction(1);

    dislikeButton.onclick = () => putReaction(-1);

    removeButton.onclick = deleteReaction;


    // Первоначальная загрузка реакций

    setDisabled(true);

    loadReactions().finally(() => setDisabled(false));

    return box;
}
// Загрузка и удаление комментариев

async function loadComments() {
    await ready;

    try {
        const rows = await futureApi(
            'commentsList',
            `/movies/${id}/comments`
        );

        const list = $('commentsList');

        if (!rows.length) {
            return empty(
                list,
                'Комментариев пока нет.'
            );
        }

        list.replaceChildren(...rows.map(c => {

            const n = el(
                'article',
                null,
                'comment'
            );

            n.append(
                el('strong', c.username),
                el('div', c.created_at, 'muted'),
                el('p', c.text)
            );

            n.append(createCommentReactions(c.id));

            // Проверка принадлежности комментария

            const isOwner = !!user && (
                c.user_id != null &&
                (user.user_id ?? user.id) != null

                    ? String(c.user_id) ===
                      String(user.user_id ?? user.id)

                    : user.username === c.username
            );

            // Кнопка удаления для автора и администратора
            // Отправка жалобы на комментарий

if (user && !isOwner) {

    const reportButton = el(
        'button',
        '⚑ Пожаловаться',
        'reaction-btn report-btn'
    );

    reportButton.type = 'button';

    reportButton.onclick = async () => {

        if (!confirm('Пожаловаться на комментарий?')) {
            return;
        }

        reportButton.disabled = true;

        try {

            await api(
                query('/comments/report', {
                    comment_id: c.id
                }),
                {
                    method: 'PUT',
                    auth: true
                }
            );

            reportButton.textContent = '✓ Жалоба отправлена';

            toast('Жалоба отправлена');

        }
        catch (e) {

            if (e.status === 409) {

                reportButton.textContent = 'Жалоба уже отправлена';

            }
            else {

                reportButton.disabled = false;

            }

            toast(e.message, true);
        }
    };

    n.querySelector('.comment-reactions')
        .append(reportButton);
}

            if (isOwner || isAdmin()) {

                const b = el(
                    'button',
                    'Удалить',
                    'btn danger'
                );

                b.type = 'button';

                b.onclick = async () => {

                    if (!confirm('Удалить комментарий?')) {
                        return;
                    }

                    b.disabled = true;

                    try {

                        // Удаление собственного комментария

                        if (isOwner) {

                            await api(
                                `/movies/${id}/comment/${c.id}`,
                                {
                                    method: 'DELETE',
                                    auth: true
                                }
                            );

                        }

                        // Удаление чужого комментария администратором

                        else {

                            await api(
                                query(
                                    '/admin/movies/comment/delete',
                                    {
                                        comment_id: c.id
                                    }
                                ),
                                {
                                    method: 'DELETE',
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
        empty(
            $('commentsList'),
            e.message
        );
    }
}


// Загрузка прогресса просмотра

async function loadProgress() {

    const version = ++sessionVersion;

    lastSaved = -1;
    lastTime = 0;

    $('progressLabel').textContent = '';

    $('criticNote').hidden =
        user?.role !== 'critic';

    if (!user) {
        return;
    }

    if (!features.progress) {
        $('progressLabel').textContent =
            'История просмотров: API ещё не подключён';

        return;
    }

    try {

        const r = await futureApi(
            'progress',
            `/me/history/${id}`,
            {
                auth: true
            }
        );

        if (version !== sessionVersion) {
            return;
        }

        lastSaved = r.progress ?? -1;

        $('progressLabel').textContent =
            r.progress == null
                ? ''
                : `Просмотрено: ${r.progress}%`;

    }
    catch (e) {

        if (version === sessionVersion) {
            toast(e.message, true);
        }

    }
}


// Сохранение прогресса просмотра

async function saveProgress(
    force = false,
    manual = false
) {

    if (!features.progress) {

        if (manual) {
            toast(pendingMessage, true);
        }

        return;
    }

    if (
        !user ||
        !movie ||
        (
            !manual &&
            (
                !Number.isFinite(player.duration) ||
                player.duration <= 0
            )
        )
    ) {
        return;
    }

    const progress = manual
        ? 100
        : Math.min(
            100,
            Math.max(
                0,
                Math.floor(
                    player.currentTime /
                    player.duration * 100
                )
            )
        );

    const version = sessionVersion;

    if (
        !force &&
        (
            progress <= lastSaved ||
            Date.now() - lastTime < 10000
        )
    ) {
        return;
    }

    lastTime = Date.now();

    try {

        const r = await futureApi(
            'progress',
            `/me/history/${id}`,
            {
                method: 'PUT',
                auth: true,
                body: {
                    progress
                }
            }
        );

        if (version !== sessionVersion) {
            return;
        }

        lastSaved = r.progress;

        $('progressLabel').textContent =
            `Просмотрено: ${r.progress}%`;

        if (manual) {
            toast('Фильм отмечен как просмотренный');
        }

    }
    catch (e) {

        if (
            version === sessionVersion &&
            force
        ) {
            toast(e.message, true);
        }

    }
}


// Универсальная функция для кнопок

function action(button, path, message) {

    $(button).onclick = async () => {

        const b = $(button);

        b.disabled = true;

        try {

            await api(path, {
                method: 'PATCH',
                auth: true
            });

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


// Проверка ID фильма

if (!Number.isSafeInteger(id) || id < 1) {

    $('movieError').textContent =
        'Некорректный ID фильма.';

}
else {

    await ready;

    try {

        // Загрузка информации о фильме

        await loadMovie();

        await Promise.all([
            loadComments(),
            loadProgress()
        ]);


        // Добавление в избранное

        action(
            'favorite',
            `/movies/${id}/fav`,
            'Добавлено в избранное'
        );


        // Добавление в неинтересное

        action(
            'notfavorite',
            `/movies/${id}/notfav`,
            'Отмечено как неинтересное'
        );


        // Отметка фильма как просмотренного

        $('watched').onclick = () => {
            saveProgress(true, true);
        };


        // Выставление оценки

        bindForm('ratingForm', async (data) => {

            await api(
                query(
                    `/movies/${id}/rating`,
                    {
                        rating: data.rating
                    }
                ),
                {
                    method: 'PATCH',
                    auth: true
                }
            );

            const updated = await api(
                `/movies/${id}`
            );

            $('movieScore').textContent =
                `★ ${updated.avg} / 10 · ${updated.users_ratings} голосов`;

            toast('Оценка сохранена');

        });


        // Добавление комментария

        bindForm('commentForm', async (data, f) => {

            const posted = await api(
                `/movies/${id}/comment`,
                {
                    method: 'POST',
                    auth: true,
                    body: data
                }
            );

            f.reset();

            if (features.commentsList) {

                await loadComments();

            }
            else {

                const n = el(
                    'article',
                    null,
                    'comment'
                );

                n.append(
                    el('strong', user.username),
                    el('p', posted.text)
                );

                $('commentsList').append(n);

            }

            toast('Комментарий добавлен');

        });


        // Автоматическое сохранение просмотра

        player.addEventListener(
            'timeupdate',
            () => saveProgress()
        );

        player.addEventListener(
            'pause',
            () => saveProgress(true)
        );

        player.addEventListener(
            'ended',
            () => saveProgress(true)
        );


        // Обновление интерфейса после входа или выхода

        document.addEventListener('authchange', () => {

            loadComments();

            loadProgress();

        });

    }
    catch (e) {

        $('movieError').textContent = e.message;

    }
}