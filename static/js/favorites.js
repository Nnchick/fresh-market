/**
 * Избранное — добавление/удаление через AJAX
 */

function getCsrfForFav() {
    return document.querySelector('[name=csrfmiddlewaretoken]')?.value ||
        document.cookie.match(/csrftoken=([^;]+)/)?.[1] || '';
}

function updateFavoritesBadge(count) {
    const badge = document.getElementById('favorites-badge');
    if (!badge) return;
    const n = parseInt(count, 10) || 0;
    badge.textContent = n;
    badge.classList.toggle('d-none', n <= 0);
}

function addToFavorites(productId) {
    if (!productId || !window.FAVORITES_ADD_URL) return Promise.reject();
    const fd = new FormData();
    fd.append('product_id', productId);
    fd.append('csrfmiddlewaretoken', getCsrfForFav());
    return fetch(window.FAVORITES_ADD_URL, {
        method: 'POST',
        body: fd,
        credentials: 'same-origin',
        headers: { 'X-Requested-With': 'XMLHttpRequest', 'X-CSRFToken': getCsrfForFav() }
    }).then(r => r.json());
}

function removeFromFavorites(productId) {
    if (!productId || !window.FAVORITES_REMOVE_BASE) return Promise.reject();
    const url = window.FAVORITES_REMOVE_BASE.replace('0', productId);
    const fd = new FormData();
    fd.append('csrfmiddlewaretoken', getCsrfForFav());
    return fetch(url, {
        method: 'POST',
        body: fd,
        credentials: 'same-origin',
        headers: { 'X-Requested-With': 'XMLHttpRequest', 'X-CSRFToken': getCsrfForFav() }
    }).then(r => r.json());
}

function initFavorites() {
    document.addEventListener('click', function(e) {
        const addBtn = e.target.closest('[data-fav-add]');
        const removeBtn = e.target.closest('[data-fav-remove]');
        const dropdownRemove = e.target.closest('.favorites-remove');

        if (addBtn) {
            e.preventDefault();
            e.stopPropagation();
            const pid = addBtn.dataset.productId;
            if (!pid) return;
            addToFavorites(pid).then(function(data) {
                if (data.success) {
                    updateFavoritesBadge(data.favorite_count);
                    addBtn.classList.add('in-favorites');
                    addBtn.setAttribute('data-fav-remove', '');
                    addBtn.removeAttribute('data-fav-add');
                    addBtn.innerHTML = '<i class="fas fa-heart text-danger"></i>';
                    addBtn.title = 'Удалить из избранного';
                }
            }).catch(function() {
                console.error('Ошибка добавления в избранное');
            });
        }

        if (removeBtn || dropdownRemove) {
            e.preventDefault();
            e.stopPropagation();
            const btn = removeBtn || dropdownRemove;
            const pid = btn.getAttribute('data-product-id');
            if (!pid) return;
            removeFromFavorites(pid).then(function(data) {
                if (data.success) {
                    updateFavoritesBadge(data.favorite_count);
                    const cardFav = document.querySelector('[data-fav-remove][data-product-id="' + pid + '"]');
                    if (cardFav) {
                        cardFav.classList.remove('in-favorites');
                        cardFav.setAttribute('data-fav-add', '');
                        cardFav.removeAttribute('data-fav-remove');
                        cardFav.innerHTML = '<i class="far fa-heart"></i>';
                        cardFav.title = 'В избранное';
                    }
                    const dropdownItem = btn.closest('.dropdown-item');
                    if (dropdownItem) {
                        const li = dropdownItem.closest('li');
                        if (li) li.remove();
                    }
                    const card = btn.closest('.col-6, .col-md-4, .col-lg-3');
                    if (card && document.body.classList.contains('favorites-page')) {
                        card.remove();
                    }
                }
            });
        }
    });
}

document.addEventListener('DOMContentLoaded', initFavorites);
