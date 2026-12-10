/* Reviews stay readable as a native horizontal strip if Swiper is unavailable. */
(() => {
    const section = document.querySelector('.home-reviews');
    if (!section || !window.Swiper) return;
    const motion = window.matchMedia('(prefers-reduced-motion: reduce)');
    let hovered = false;
    let inView = !('IntersectionObserver' in window);
    const slider = new window.Swiper(section.querySelector('.swiper'), {
        slidesPerView: 1,
        spaceBetween: 16,
        loop: true,
        speed: motion.matches ? 0 : 650,
        autoplay: { delay: 5000, disableOnInteraction: false },
        breakpoints: { 600: { slidesPerView: 2 }, 960: { slidesPerView: 3 } },
        // Keep the cards' native link roles and names for keyboard/screen-reader use.
        a11y: { enabled: false }
    });
    function sync() {
        slider.params.speed = motion.matches ? 0 : 650;
        if (motion.matches || hovered || !inView || document.hidden || section.contains(document.activeElement)) {
            slider.autoplay.stop();
        } else {
            slider.autoplay.start();
        }
    }
    section.addEventListener('mouseenter', () => { hovered = true; sync(); });
    section.addEventListener('mouseleave', () => { hovered = false; sync(); });
    section.addEventListener('focusin', sync);
    section.addEventListener('focusout', () => window.setTimeout(sync, 0));
    document.addEventListener('visibilitychange', sync);
    motion.addEventListener('change', sync);
    if ('IntersectionObserver' in window) {
        const observer = new window.IntersectionObserver(entries => {
            inView = entries[0].isIntersecting;
            sync();
        }, { threshold: 0.2 });
        observer.observe(section);
    }
    sync();
})();
