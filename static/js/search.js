/**
 * Поиск с автодополнением
 */
(function() {
    let searchTimeout;
    let activeController = null;
    let requestSeq = 0;
    const minLength = 2;
    const delayMs = 300;

    function initSearch() {
        const input = document.getElementById('header-search');
        const resultsEl = document.getElementById('search-results');
        if (!input || !resultsEl) return;

        input.addEventListener('input', function() {
            const q = this.value.trim();
            clearTimeout(searchTimeout);
            if (activeController) activeController.abort();
            if (q.length < minLength) {
                resultsEl.style.display = 'none';
                resultsEl.innerHTML = '';
                return;
            }
            searchTimeout = setTimeout(function() {
                const reqId = ++requestSeq;
                activeController = new AbortController();
                fetch(window.SEARCH_URL + '?q=' + encodeURIComponent(q), {
                    signal: activeController.signal,
                    credentials: 'same-origin'
                })
                    .then(r => r.ok ? r.json() : Promise.reject())
                    .then(function(data) {
                        if (reqId !== requestSeq) return;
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
                    .catch(function(err) {
                        if (err && err.name === 'AbortError') return;
                        resultsEl.style.display = 'none';
                    });
            }, delayMs);
        });

        input.addEventListener('keydown', function(e) {
            if (e.key === 'Enter') {
                e.preventDefault();
                const q = input.value.trim();
                if (q.length >= 1) {
                    window.location.href = (window.CATALOG_URL || '/catalog/') + '?q=' + encodeURIComponent(q);
                }
            }
            if (e.key === 'Escape') {
                resultsEl.style.display = 'none';
            }
        });

        document.addEventListener('click', function(e) {
            if (!e.target.closest('.search-wrap')) {
                resultsEl.style.display = 'none';
            }
        });

        input.addEventListener('blur', function() {
            setTimeout(function() { resultsEl.style.display = 'none'; }, 180);
        });

        input.addEventListener('focus', function() {
            if (resultsEl.innerHTML && input.value.trim().length >= minLength) {
                resultsEl.style.display = 'block';
            }
        });
    }

    function escapeHtml(text) {
        const div = document.createElement('div');
        div.textContent = text;
        return div.innerHTML;
    }

    document.addEventListener('DOMContentLoaded', initSearch);
})();
