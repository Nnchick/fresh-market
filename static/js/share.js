document.addEventListener('DOMContentLoaded', function() {
    document.querySelectorAll('.share-copy').forEach(function(btn) {
        btn.addEventListener('click', function() {
            var url = btn.getAttribute('data-url');
            if (url && navigator.clipboard) {
                navigator.clipboard.writeText(url).then(function() {
                    var old = btn.textContent;
                    btn.textContent = '✓';
                    setTimeout(function() { btn.textContent = old; }, 1500);
                });
            }
        });
    });
});
