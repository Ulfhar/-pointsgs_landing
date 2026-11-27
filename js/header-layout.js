// Navigation is in the HTML; only its responsive height needs JavaScript.
(function () {
    const header = document.querySelector('.fixed-header');
    if (!header) return;
    function measure() {
        document.documentElement.style.setProperty('--home-header-height', Math.ceil(header.getBoundingClientRect().height) + 'px');
    }
    measure();
    if ('ResizeObserver' in window) new ResizeObserver(measure).observe(header);
    else window.addEventListener('resize', measure);
})();
