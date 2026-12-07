// Mobile menu, shared by every page. It is bound as soon as the page is parsed, so the menu
// works on the home page while aggregate.js is still loading the sections.
(function () {
    const toggle = document.getElementById('mobileMenuToggle');
    const links = document.getElementById('navLinks');
    if (!toggle || !links) return;

    const isOpen = () => links.classList.contains('active');
    const setOpen = (open) => {
        links.classList.toggle('active', open);
        toggle.setAttribute('aria-expanded', open ? 'true' : 'false');
        toggle.setAttribute('aria-label', open ? 'Close navigation menu' : 'Open navigation menu');
    };

    // Opening moves focus into the menu, because the links come before the toggle in the page.
    toggle.addEventListener('click', () => {
        const open = !isOpen();
        setOpen(open);
        if (open) links.querySelector('a')?.focus();
    });

    // Following a link, or clicking outside the menu, closes it.
    links.addEventListener('click', (e) => {
        if (e.target.closest('a')) setOpen(false);
    });
    document.addEventListener('click', (e) => {
        if (isOpen() && !links.contains(e.target) && !toggle.contains(e.target)) setOpen(false);
    });

    // Escape closes it and hands focus back to the toggle.
    document.addEventListener('keydown', (e) => {
        if (e.key === 'Escape' && isOpen()) {
            setOpen(false);
            toggle.focus();
        }
    });
})();
