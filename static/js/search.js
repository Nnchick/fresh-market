/**
 * Поиск с автодополнением
 */
(function() {
    let searchTimeout;
    const minLength = 2;
    const delayMs = 300;

    function initSearch() {
        const input = document.getElementById('header-search');
        const resultsEl = document.getElementById('search-results');
        if (!input || !resultsEl) return;

        input.addEventListener('input', function() {
            const q = this.value.trim();
            clearTimeout(searchTimeout);
            if (q.length < minLength) {
                resultsEl.style.display = 'none';
                resultsEl.innerHTML = '';
                return;
            }
            searchTimeout = setTimeout(function() {
                fetch(window.SEARCH_URL + '?q=' + encodeURIComponent(q))
                    .then(r => r.json())
                    .then(function(data) {
                        if (data.results && data.results.length > 0) {
                            var items = data.results.map(function(p) {
                                return '<a class="dropdown-item d-flex justify-content-between align-items-center py-2" href="' + p.url + '">' +
                                    '<span>' + escapeHtml(p.name) + '</span>' +
                                    '<span class="text-success small">' + Math.round(p.price) + ' ₽</span>' +
                                    '</a>';
                            }).join('');
                            items += '<a class="dropdown-item text-center border-top py-2 small" href="' + (window.CATALOG_URL || '/catalog/') + '?q=' + encodeURIComponent(q) + '">Все результаты →</a>';
                            resultsEl.innerHTML = items;
                            resultsEl.style.display = 'block';
                        } else {
                            resultsEl.innerHTML = '<div class="dropdown-item text-muted">Ничего не найдено</div>';
                            resultsEl.style.display = 'block';
                        }
                    })
                    .catch(function() {
                        resultsEl.style.display = 'none';
                    });
            }, delayMs);
        });

        input.addEventListener('blur', function() {
            setTimeout(function() { resultsEl.style.display = 'none'; }, 200);
        });

        input.addEventListener('focus', function() {
            if (resultsEl.innerHTML) resultsEl.style.display = 'block';
        });
    }

    function escapeHtml(text) {
        const div = document.createElement('div');
        div.textContent = text;
        return div.innerHTML;
    }

    document.addEventListener('DOMContentLoaded', initSearch);
})();
