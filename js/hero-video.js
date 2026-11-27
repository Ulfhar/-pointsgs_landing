// Decorative hero video: load only when motion is allowed and the hero is visible.
(function () {
    const hero = document.querySelector('.home-hero');
    const video = hero && hero.querySelector('.home-hero-video');
    if (!video) return;

    const motion = window.matchMedia('(prefers-reduced-motion: reduce)');
    const initialBounds = hero.getBoundingClientRect();
    let inView = initialBounds.bottom > 0 && initialBounds.top < window.innerHeight;
    let loaded = false;
    let failed = false;
    let requestId = 0;
    const sources = Array.from(video.querySelectorAll('source[data-src]'));
    const regularSources = sources.map(source => source.dataset.src);
    const regularPoster = video.poster;
    const media = hero.querySelector('.home-hero-media');
    let activeEvent = null;

    function eventPeriod(yearOffset = 0) {
        const start = hero.dataset.halloweenStart;
        const end = hero.dataset.halloweenEnd;
        const annual = /^\d{2}-\d{2}$/.test(start) && /^\d{2}-\d{2}$/.test(end);
        if (!annual) return { start: Date.parse(start), end: Date.parse(end), annual };
        const timeZone = hero.dataset.eventTimezone || 'Europe/Kyiv';
        const year = Number(new Intl.DateTimeFormat('en', { timeZone, year: 'numeric' }).format(Date.now())) + yearOffset;
        function midnight(monthDay) {
            const parts = new Intl.DateTimeFormat('en', { timeZone, timeZoneName: 'longOffset' })
                .formatToParts(new Date(`${year}-${monthDay}T12:00:00Z`));
            const offset = parts.find(part => part.type === 'timeZoneName').value.replace('GMT', '') || 'Z';
            return Date.parse(`${year}-${monthDay}T00:00:00${offset}`);
        }
        return { start: midnight(start), end: midnight(end), annual };
    }

    function selectMedia() {
        const now = Date.now();
        const { start: eventStart, end: eventEnd } = eventPeriod();
        const scheduled = eventStart < eventEnd && now >= eventStart && now < eventEnd;
        const halloween = hero.dataset.heroEvent === 'halloween' ||
            (hero.dataset.heroEvent === 'auto' && scheduled);
        const event = halloween ? 'halloween' : 'default';
        if (activeEvent === event) return;
        if (activeEvent !== null) stop(true);
        activeEvent = event;
        hero.dataset.activeHeroEvent = event;
        video.poster = halloween ? video.dataset.halloweenPoster : regularPoster;
        media.style.setProperty('--hero-poster', `url("${video.poster}")`);
        sources.forEach((source, index) => {
            source.dataset.src = halloween ? source.dataset.halloweenSrc : regularSources[index];
        });
        loaded = false;
        failed = false;
    }

    // Keep a page left open across an event boundary in sync, too.
    function scheduleEventBoundary() {
        if (hero.dataset.heroEvent !== 'auto') return;
        const now = Date.now();
        let period = eventPeriod();
        if (period.annual && now >= period.end) period = eventPeriod(1);
        const { start: eventStart, end: eventEnd } = period;
        if (!(eventStart < eventEnd)) return;
        const next = [eventStart, eventEnd].find(boundary => boundary > now);
        if (next === undefined) return;
        window.setTimeout(() => {
            syncPlayback();
            scheduleEventBoundary();
        }, Math.min(next - now, 2147483647));
    }

    // Set properties as well as HTML attributes for mobile autoplay policies.
    video.muted = true;
    video.defaultMuted = true;

    function stop(showPoster) {
        requestId += 1;
        video.pause();
        if (showPoster) hero.classList.remove('is-video-playing');
    }

    function syncPlayback() {
        selectMedia();
        if (motion.matches || failed) {
            stop(true);
            return;
        }
        if (document.hidden || !inView) {
            stop(false);
            return;
        }
        if (!loaded) {
            sources.forEach(source => {
                source.src = source.dataset.src;
            });
            video.preload = 'auto';
            video.load();
            loaded = true;
        }
        if (!video.paused) return;

        const thisRequest = ++requestId;
        const playback = video.play();
        if (playback && typeof playback.catch === 'function') {
            playback.catch(() => {
                // A browser may reject autoplay; the poster remains the background.
                // Ignore old requests interrupted by an intentional pause.
                if (thisRequest === requestId) hero.classList.remove('is-video-playing');
            });
        }
    }

    video.addEventListener('playing', () => {
        if (motion.matches || document.hidden || !inView || failed) {
            stop(motion.matches || failed);
            return;
        }
        hero.classList.add('is-video-playing');
    });
    video.addEventListener('error', () => {
        failed = true;
        stop(true);
    });
    document.addEventListener('visibilitychange', syncPlayback);
    if (motion.addEventListener) motion.addEventListener('change', syncPlayback);
    else motion.addListener(syncPlayback);

    if ('IntersectionObserver' in window) {
        const observer = new IntersectionObserver(entries => {
            inView = entries[0].isIntersecting;
            syncPlayback();
        }, { threshold: 0.01 });
        observer.observe(hero);
    }

    syncPlayback();
    scheduleEventBoundary();
})();
