/**
 * Быстрый просмотр товара — модалка
 */
(function() {
    function init() {
        document.addEventListener('click', function(e) {
            var btn = e.target.closest('[data-quick-view]');
            if (!btn) return;
            e.preventDefault();
            e.stopPropagation();
            var pid = btn.getAttribute('data-product-id');
            if (!pid) return;
            openQuickView(pid);
        });
    }

    function openQuickView(productId) {
        var modal = document.getElementById('quickViewModal');
        var body = document.getElementById('quickViewBody');
        var titleEl = document.getElementById('quickViewTitle');
        if (!modal || !body) return;

        body.innerHTML = '<div class="text-center py-4"><span class="spinner-border"></span></div>';
        var modalInstance = new bootstrap.Modal(modal);
        modalInstance.show();

        var url = (window.QUICK_VIEW_URL || '/product/999/quick-view/').replace('999', productId);

        fetch(url)
            .then(function(r) { return r.json(); })
            .then(function(data) {
                if (!data.success) {
                    body.innerHTML = '<p class="text-muted">Товар не найден</p>';
                    return;
                }
                titleEl.textContent = data.name;
                var imgUrl = data.image || 'https://picsum.photos/seed/' + productId + '/400/400';
                var priceHtml = data.discount
                    ? '<s class="text-muted">' + Math.round(data.price) + ' ₽</s> <span class="text-success fw-bold fs-4">' + Math.round(data.price_discount) + ' ₽</span>'
                    : '<span class="text-success fw-bold fs-4">' + Math.round(data.price) + ' ₽</span>';
                var inCart = document.getElementById('cart-badge') && !document.getElementById('cart-badge').classList.contains('d-none');
                var cartBtn = inCart
                    ? '<button type="button" class="btn btn-outline-secondary" data-cart-remove data-product-id="' + productId + '">В корзине</button>'
                    : '<button type="button" class="btn btn-success" data-cart-add data-product-id="' + productId + '" data-quantity="1">В корзину</button>';

                body.innerHTML = '<div class="row g-3">' +
                    '<div class="col-6"><img src="' + imgUrl + '" class="img-fluid rounded" alt=""></div>' +
                    '<div class="col-6">' +
                    '<p class="text-muted small mb-1">' + data.category + '</p>' +
                    '<p class="mb-2">' + priceHtml + ' за ' + data.unit + '</p>' +
                    '<p class="small text-muted">В наличии: ' + data.stock + '</p>' +
                    '<a href="' + data.url + '" class="btn btn-outline-success me-2">Подробнее</a>' +
                    '<span class="cart-btn-wrap">' + cartBtn + '</span>' +
                    '</div></div>';
            })
            .catch(function() {
                body.innerHTML = '<p class="text-danger">Ошибка загрузки</p>';
            });
    }

    document.addEventListener('DOMContentLoaded', init);
})();
