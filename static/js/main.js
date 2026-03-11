/**
 * Свежий Рынок 2025 — главный JS
 * AOS, Toast, плавный скролл
 */

document.addEventListener('DOMContentLoaded', function() {
    if (typeof AOS !== 'undefined') {
        AOS.init({ duration: 600, once: true, offset: 50 });
    }
});

// Плавный скролл для якорных ссылок
document.querySelectorAll('a[href^="#"]').forEach(function(anchor) {
    anchor.addEventListener('click', function(e) {
        const href = this.getAttribute('href');
        if (href === '#') return;
        const target = document.querySelector(href);
        if (target) {
            e.preventDefault();
            target.scrollIntoView({ behavior: 'smooth', block: 'start' });
        }
    });
});

// Toast-уведомления премиум
function showToast(message, type) {
    type = type || 'success';
    const container = document.getElementById('toast-container');
    if (!container) return;
    const div = document.createElement('div');
    div.className = 'toast-premium';
    div.style.borderLeftColor = type === 'success' ? '#15803d' : type === 'danger' ? '#ef4444' : '#f59e0b';
    div.innerHTML = '<i class="fas fa-check-circle me-2 text-success"></i>' + message;
    if (type === 'danger') div.innerHTML = '<i class="fas fa-exclamation-circle me-2 text-danger"></i>' + message;
    container.appendChild(div);
    setTimeout(function() {
        div.style.opacity = '0';
        div.style.transform = 'translateX(20px)';
        div.style.transition = '0.3s ease';
        setTimeout(function() { div.remove(); }, 300);
    }, 3000);
}

window.showToast = showToast;
