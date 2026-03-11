/**
 * Корзина — добавление/удаление через AJAX без перезагрузки страницы
 */

function getCookie(name) {
    let value = document.cookie.match('(^|;)\\s*' + name + '\\s*=\\s*([^;]+)');
    return value ? decodeURIComponent(value.pop()) : null;
}

function getCsrfInput() {
    const token = document.querySelector('[name=csrfmiddlewaretoken]')?.value || getCookie('csrftoken') || window.CSRF_TOKEN;
    return token;
}

function updateCartBadge(count) {
    const badge = document.getElementById('cart-badge');
    if (badge) {
        const num = parseFloat(count) || 0;
        badge.textContent = Math.round(num);
        badge.classList.toggle('d-none', num <= 0);
    }
    // Синхронизация выпадающего списка с бейджем (dropdown — статичный HTML)
    const emptyBlock = document.getElementById('cart-dropdown-empty');
    const hasItemsBlock = document.getElementById('cart-dropdown-has-items');
    const num = parseFloat(count) || 0;
    if (emptyBlock) emptyBlock.classList.toggle('d-none', num > 0);
    if (hasItemsBlock) hasItemsBlock.classList.toggle('d-none', num <= 0);
}

function showToast(message, type) {
    if (typeof window.showToast === 'function') {
        window.showToast(message, type);
    } else {
        const alertDiv = document.createElement('div');
        alertDiv.className = 'alert alert-' + (type || 'success') + ' alert-dismissible fade show position-fixed';
        alertDiv.style.cssText = 'top: 80px; right: 20px; z-index: 9999; min-width: 250px;';
        alertDiv.innerHTML = message + '<button type="button" class="btn-close" data-bs-dismiss="alert"></button>';
        document.body.appendChild(alertDiv);
        setTimeout(() => alertDiv.remove(), 3000);
    }
}

function initCartButtons() {
    document.addEventListener('click', function(e) {
        const addBtn = e.target.closest('[data-cart-add]');
        const removeBtn = e.target.closest('[data-cart-remove]');
        if (addBtn) {
            e.preventDefault();
            e.stopPropagation();
            const productId = addBtn.dataset.productId;
            const qtyInput = addBtn.closest('.cart-detail-wrap')?.querySelector('#quantity') || addBtn.closest('.row')?.querySelector('#quantity');
            const quantity = qtyInput ? qtyInput.value : (addBtn.dataset.quantity || 1);
            addToCart(productId, quantity, addBtn);
        }
        if (removeBtn) {
            e.preventDefault();
            e.stopPropagation();
            const productId = removeBtn.dataset.productId;
            removeFromCart(productId, removeBtn);
        }
    });
}

function addToCart(productId, quantity, buttonEl) {
    if (!productId || !window.CART_ADD_URL) return;
    const formData = new FormData();
    formData.append('product_id', productId);
    formData.append('quantity', quantity);
    formData.append('csrfmiddlewaretoken', getCsrfInput());

    const headers = {
        'X-Requested-With': 'XMLHttpRequest'
    };
    const csrfToken = getCsrfInput();
    if (csrfToken) headers['X-CSRFToken'] = csrfToken;

    fetch(window.CART_ADD_URL, {
        method: 'POST',
        body: formData,
        credentials: 'same-origin',
        headers: headers
    })
    .then(r => r.json())
    .then(data => {
        if (data.success) {
            updateCartBadge(data.cart_count);
            swapToRemoveButton(buttonEl, productId);
        } else {
            showToast(data.message || 'Ошибка', 'danger');
        }
    })
    .catch(() => showToast('Ошибка сети', 'danger'));
}

function removeFromCart(productId, buttonEl) {
    if (!productId || !window.CART_REMOVE_BASE) return;
    const formData = new FormData();
    formData.append('csrfmiddlewaretoken', getCsrfInput());

    const removeUrl = window.CART_REMOVE_BASE.replace('0', productId);
    const headers = { 'X-Requested-With': 'XMLHttpRequest' };
    const csrfToken = getCsrfInput();
    if (csrfToken) headers['X-CSRFToken'] = csrfToken;

    fetch(removeUrl, {
        method: 'POST',
        body: formData,
        credentials: 'same-origin',
        headers: headers
    })
    .then(r => r.json())
    .then(data => {
        if (data.success) {
            updateCartBadge(data.cart_count);
            if (typeof swapToAddButton === 'function') swapToAddButton(buttonEl, productId);
        } else {
            showToast(data.message || 'Ошибка', 'danger');
        }
    })
    .catch(() => showToast('Ошибка сети', 'danger'));
}

function swapToRemoveButton(btn, productId) {
    const wrap = btn.closest('.cart-btn-wrap');
    if (!wrap) return;
    const isLg = btn.classList.contains('btn-lg');
    const cls = isLg ? 'btn btn-outline-secondary btn-lg' : 'btn btn-outline-secondary btn-sm flex-grow-1';
    wrap.innerHTML = '<button type="button" class="' + cls + '" data-cart-remove data-product-id="' + productId + '">В корзине</button>';
}

function swapToAddButton(btn, productId) {
    const wrap = btn.closest('.cart-btn-wrap');
    if (!wrap) return;
    const isLg = btn.classList.contains('btn-lg');
    const cls = isLg ? 'btn btn-success btn-lg' : 'btn btn-success btn-sm flex-grow-1';
    wrap.innerHTML = '<button type="button" class="' + cls + '" data-cart-add data-product-id="' + productId + '" data-quantity="1">В корзину</button>';
}

function updateCartItem(productId, quantity, rowEl) {
    if (!productId || !window.CART_UPDATE_URL) return Promise.reject();
    const formData = new FormData();
    formData.append('product_id', productId);
    formData.append('quantity', quantity);
    formData.append('csrfmiddlewaretoken', getCsrfInput());

    const headers = { 'X-Requested-With': 'XMLHttpRequest' };
    const csrf = getCsrfInput();
    if (csrf) headers['X-CSRFToken'] = csrf;

    return fetch(window.CART_UPDATE_URL, {
        method: 'POST',
        body: formData,
        credentials: 'same-origin',
        headers: headers
    })
    .then(r => r.json())
    .then(data => {
        if (!data.success) throw new Error('Ошибка');
        return data;
    });
}

function initCartPage() {
    const items = document.querySelectorAll('.cart-item-card');
    items.forEach(function(card) {
        const input = card.querySelector('.qty-input');
        const minusBtn = card.querySelector('.qty-minus');
        const plusBtn = card.querySelector('.qty-plus');
        const totalEl = card.querySelector('.item-total-value');
        const productId = card.dataset.productId;
        const stock = parseFloat(card.dataset.stock) || 999;

        function doUpdate(newQty) {
            newQty = Math.max(0, Math.min(stock, Math.floor(parseFloat(newQty) || 1)));
            input.value = newQty;
            const loading = card.classList.add('updating');
            updateCartItem(productId, newQty, card).then(function(data) {
                if (data.removed) {
                    totalEl.textContent = '0';
                    card.style.opacity = '0';
                    card.style.transform = 'translateX(-20px)';
                    setTimeout(function() {
                        card.remove();
                        if (document.querySelectorAll('.cart-item-card').length === 0) window.location.reload();
                    }, 300);
                } else {
                    totalEl.textContent = Math.round(data.item_total);
                }
                if (data.cart_count !== undefined) updateCartBadge(data.cart_count);
                var sub = document.getElementById('summary-subtotal');
                var del = document.getElementById('summary-delivery');
                var tot = document.getElementById('summary-total');
                if (sub) sub.textContent = Math.round(data.cart_total) + ' ₽';
                if (del) del.innerHTML = (data.cart_total_with_delivery - data.cart_total) <= 0 ? '<span class="text-success">Бесплатно</span>' : Math.round(data.cart_total_with_delivery - data.cart_total) + ' ₽';
                if (tot) tot.textContent = Math.round(data.cart_total_with_delivery) + ' ₽';
            }).catch(function() {
                showToast('Ошибка обновления', 'danger');
            }).finally(function() {
                card.classList.remove('updating');
            });
        }

        minusBtn && minusBtn.addEventListener('click', function() {
            var v = Math.floor(parseFloat(input.value) || 1);
            doUpdate(v - 1);
        });
        plusBtn && plusBtn.addEventListener('click', function() {
            var v = Math.floor(parseFloat(input.value) || 0);
            doUpdate(v + 1);
        });
        input && input.addEventListener('change', function() {
            doUpdate(input.value);
        });
    });

    document.querySelectorAll('.btn-cart-remove').forEach(function(btn) {
        btn.addEventListener('click', function(e) {
            e.preventDefault();
            const productId = btn.dataset.productId;
            const card = btn.closest('.cart-item-card');
            const formData = new FormData();
            formData.append('csrfmiddlewaretoken', getCsrfInput());
            const removeUrl = (window.CART_REMOVE_BASE || '').replace('0', productId);
            if (!removeUrl) return;
            const headers = { 'X-Requested-With': 'XMLHttpRequest' };
            const csrf = getCsrfInput();
            if (csrf) headers['X-CSRFToken'] = csrf;
            fetch(removeUrl, { method: 'POST', body: formData, credentials: 'same-origin', headers: headers })
                .then(function(r) { return r.json(); })
                .then(function(data) {
                    if (data.success) {
                        updateCartBadge(data.cart_count);
                        var sub = document.getElementById('summary-subtotal');
                        var del = document.getElementById('summary-delivery');
                        var tot = document.getElementById('summary-total');
                        if (sub) sub.textContent = Math.round(data.cart_total || 0) + ' ₽';
                        if (del) del.innerHTML = (data.cart_total_with_delivery - (data.cart_total || 0)) <= 0 ? '<span class="text-success">Бесплатно</span>' : Math.round((data.cart_total_with_delivery || 0) - (data.cart_total || 0)) + ' ₽';
                        if (tot) tot.textContent = Math.round(data.cart_total_with_delivery || 0) + ' ₽';
                        if (card) {
                            card.style.opacity = '0';
                            card.style.transform = 'translateX(-20px)';
                            setTimeout(function() {
                                card.remove();
                                if (document.querySelectorAll('.cart-item-card').length === 0) {
                                    window.location.reload();
                                }
                            }, 300);
                        }
                    }
                });
        });
    });
}

window.initCartPage = initCartPage;

document.addEventListener('DOMContentLoaded', initCartButtons);
