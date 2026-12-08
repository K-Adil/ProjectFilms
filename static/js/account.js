import { $, api, ready, user, roleName, empty, movieCard, futureApi } from './common.js';
let collection = 'favorites', seq = 0;
async function load() {
    const n = ++seq;
    $('accountGate').hidden = !!user;
    $('accountPanel').hidden = !user;
    $('accountInfo').textContent = user ? `${user.username} · ${roleName(user.role)}` : '';
    if (!user) {
        $('collectionList').replaceChildren();
        return;
    }
    empty($('collectionList'), 'Загрузка…');
    try {
        const rows = await futureApi(collection, '/me/' + collection, { auth: true });
        if (n !== seq)
            return;
        if (rows.length)
            $('collectionList').replaceChildren(...rows.map(movieCard));
        else
            empty($('collectionList'), 'В этой коллекции пока нет фильмов.');
    }
    catch (e) {
        if (n === seq)
            empty($('collectionList'), e.message);
    }
}
$('collectionTabs').onclick = e => {
    const b = e.target.closest('[data-collection]');
    if (!b)
        return;
    collection = b.dataset.collection;
    document.querySelectorAll('[data-collection]').forEach(x => x.classList.toggle('active', x === b));
    load();
};
await ready;
load();
document.addEventListener('authchange', load);
