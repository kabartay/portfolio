const pages = [
    { id: 'home', url: 'index.html', title: 'Home' },
    { id: 'about', url: 'about.html', title: 'About' },
    { id: 'experience', url: 'experience.html', title: 'Experience' },
    { id: 'education', url: 'education.html', title: 'Education' },
    { id: 'projects', url: 'projects.html', title: 'Projects' },
    { id: 'achievements', url: 'achievements.html', title: 'Achievements' },
    { id: 'blog', url: 'blog.html', title: 'Blog' },
    { id: 'contact', url: 'contact.html', title: 'Contact' },
];

const mount = document.getElementById('all-sections');
const loadingIndicator = document.getElementById('loading-indicator');

// Fetches one page and returns its content as a <section>; on failure the section says so.
async function fetchSection({ id, url, title }) {
    try {
        const response = await fetch(url);
        if (!response.ok) {
            throw new Error(`HTTP ${response.status}: ${response.statusText}`);
        }

        const html = await response.text();
        const parser = new DOMParser();
        const doc = parser.parseFromString(html, 'text/html');

        const section = document.createElement('section');
        section.id = id;

        // Use the page's main section
        const mainSection = doc.querySelector('main section');
        const standaloneSection = doc.querySelector('section');

        if (mainSection) {
            section.innerHTML = mainSection.innerHTML;
        } else if (standaloneSection) {
            section.innerHTML = standaloneSection.innerHTML;
        } else {
            // Fallback: extract from main
            const main = doc.querySelector('main');
            if (main) {
                const content = main.innerHTML
                    .replace(/style="[^"]*"/g, '')
                    .replace(/style='[^']*'/g, '');
                section.innerHTML = content;
            } else {
                section.innerHTML = `
                    <div class="container">
                        <h2 class="section-title">${title}</h2>
                        <p>Content extracted from ${url}</p>
                    </div>
                `;
            }
        }

        // The blog's tag bar works only on /blog, where blog-filter.js runs.
        section.querySelectorAll('.tag-filter, .tag-filter-status').forEach((el) => el.remove());

        // Standalone pages start at <h1>; on the homepage the hero keeps the only h1, so every
        // heading of an injected page moves down one level (h1 to h2, h2 to h3, and so on).
        section.querySelectorAll('h1, h2, h3, h4, h5').forEach(h => {
            const lower = document.createElement(`h${Number(h.tagName[1]) + 1}`);
            for (const { name, value } of h.attributes) lower.setAttribute(name, value);
            lower.innerHTML = h.innerHTML;
            h.replaceWith(lower);
        });

        return section;

    } catch (error) {
        console.error(`Failed to load ${title}:`, error);

        // Create error fallback section
        const section = document.createElement('section');
        section.id = id;
        section.innerHTML = `
            <div class="container">
                <h2 class="section-title">${title}</h2>
                <p style="text-align: center; color: var(--text-light); padding: 2rem;">
                    Failed to load content from ${url}<br>
                    <small>Error: ${error.message}</small>
                </p>
            </div>
        `;
        return section;
    }
}

// Clean addresses: each section has its own path ("/projects"), which is also the address of its
// standalone page, so a reload or a shared link opens that page. "#projects" still works too.
const sectionIds = pages.map((p) => p.id);
const pathFor = (id) => (id === 'home' ? '/' : `/${id}`);
function sectionFromHref(href) {
    if (!href) return null;
    const id = href === '/' ? 'home' : href.replace(/^[#/]/, '');
    return sectionIds.includes(id) ? id : null;
}
function showPath(id) {
    if (location.pathname !== pathFor(id)) history.replaceState(null, '', pathFor(id));
}

// Setup smooth scrolling navigation
function setupSmoothScrolling() {
    const sections = document.querySelectorAll('section[id]');
    const navLinks = document.querySelectorAll('.nav-links a');


    // Active link and address follow the scroll: the current section is the last one whose top
    // has passed a third of the way down the screen. (An intersection threshold never fired for
    // sections much taller than the screen, such as Experience.)
    let current = null;
    function updateCurrent() {
        const line = window.innerHeight / 3;
        let id = sections[0]?.id;
        sections.forEach(section => { if (section.getBoundingClientRect().top <= line) id = section.id; });
        if (id === current) return;
        current = id;
        navLinks.forEach(link => link.classList.remove('active'));
        const activeLink = document.querySelector(`.nav-links a[href="${pathFor(id)}"]`);
        if (activeLink) activeLink.classList.add('active');
        if (sectionIds.includes(id)) showPath(id);
    }
    let ticking = false;
    window.addEventListener('scroll', () => {
        if (ticking) return;
        ticking = true;
        requestAnimationFrame(() => { ticking = false; updateCurrent(); });
    }, { passive: true });
    updateCurrent();

    // Links to a section (menu, logo, "Discover My Work") scroll on this page instead of loading
    // the standalone page. Modified clicks (new tab, etc.) still open the standalone page.
    document.addEventListener('click', (e) => {
        if (e.defaultPrevented || e.button !== 0 || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
        const link = e.target.closest('a[href]');
        if (!link || link.target === '_blank') return;
        const targetId = sectionFromHref(link.getAttribute('href'));
        const targetSection = targetId && document.getElementById(targetId);
        if (!targetSection) return;
        e.preventDefault();

        navLinks.forEach(l => l.classList.remove('active'));
        const navLink = document.querySelector(`.nav-links a[href="${pathFor(targetId)}"]`);
        if (navLink) navLink.classList.add('active');

        targetSection.scrollIntoView({ behavior: 'smooth', block: 'start' });
        showPath(targetId);
    });

    // Set home as active by default
    const homeLink = document.querySelector('.nav-links a[href="/"]');
    if (homeLink) homeLink.classList.add('active');
}

// Setup all interactions for loaded content
function setupInteractions() {
    // Fade-in animations
    const fadeObserver = new IntersectionObserver((entries) => {
        entries.forEach(entry => {
            if (entry.isIntersecting) {
                entry.target.classList.add('visible');
            }
        });
    }, { threshold: 0.1, rootMargin: '0px 0px -50px 0px' });

    document.querySelectorAll('.fade-in').forEach(el => {
        fadeObserver.observe(el);
    });

    // Navbar scroll effect
    // (a CSS class, so dark mode styles it; same as main.js)
    window.addEventListener('scroll', () => {
        const navbar = document.querySelector('.navbar');
        if (navbar) navbar.classList.toggle('scrolled', window.scrollY > 80);
    }, { passive: true });

    // Scroll progress bar
    const scrollProgress = document.getElementById('scrollProgress');
    if (scrollProgress) {
        window.addEventListener('scroll', () => {
            const { scrollTop, scrollHeight, clientHeight } = document.documentElement;
            const pct = scrollHeight - clientHeight > 0 ? (scrollTop / (scrollHeight - clientHeight)) * 100 : 0;
            scrollProgress.style.width = pct + '%';
        }, { passive: true });
    }

    // The mobile menu is bound by menu.js as soon as the page is parsed.

    // Back to top button
    const backToTopBtn = document.getElementById('backToTop');
    if (backToTopBtn) {
        window.addEventListener('scroll', () => {
            if (window.scrollY > 300) {
                backToTopBtn.classList.add('visible');
            } else {
                backToTopBtn.classList.remove('visible');
            }
        });

        backToTopBtn.addEventListener('click', () => {
            window.scrollTo({ top: 0, behavior: 'smooth' });
        });
    }


}

// Type the hero name once, as soon as the hero is on screen. Screen readers get the full
// name from aria-label, and reduced-motion users see it immediately.
function typeHeroTitle() {
    const heroTitle = document.querySelector('#home h1');
    if (!heroTitle || window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
    const text = heroTitle.textContent.trim();
    heroTitle.setAttribute('aria-label', text);
    heroTitle.textContent = '';
    let i = 0;
    (function typeWriter() {
        if (i < text.length) {
            heroTitle.textContent += text.charAt(i++);
            setTimeout(typeWriter, 70);
        }
    })();
}

// Main initialization
async function init() {
    // An old "/#projects" link: remember the section, scroll there once everything has loaded,
    // and show the clean address. Any other hash is dropped so the page starts at the top.
    const linkedSection = sectionFromHref(window.location.hash);
    if (window.location.hash) {
        history.replaceState(null, '', window.location.pathname);
    }

    try {

        // The hero is static HTML in index.html, so crawlers and no-JS readers see it.
        // Start every other fetch at once, then append the sections in page order as each arrives.
        typeHeroTitle();
        const loads = pages.slice(1).map((page) => fetchSection(page));
        for (const load of loads) {
            mount.appendChild(await load);
        }
        loadingIndicator.style.display = 'none';

        // Setup all functionality
        setupSmoothScrolling();
        setupInteractions();
        if (linkedSection && linkedSection !== 'home') {
            document.getElementById(linkedSection)?.scrollIntoView({ block: 'start' });
            showPath(linkedSection);
        }

    } catch (error) {
        console.error('Error loading portfolio:', error);
        loadingIndicator.style.display = 'none'; // For Option 2
        loadingIndicator.innerHTML = `
            <div style="color: red; text-align: center;">
                <h3>Error Loading Portfolio</h3>
                <p>${error.message}</p>
                <button onclick="location.reload()" style="margin-top: 1rem; padding: 0.5rem 1rem; border: none; border-radius: 5px; background: var(--primary-color); color: white; cursor: pointer;">
                    Retry
                </button>
            </div>
        `;
    }
}

// Start when DOM is ready
if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', () => {
        init();
        setupPaletteToggle();
        setupThemeToggle();
    });
} else {
    init();
    setupPaletteToggle();
    setupThemeToggle();
}

function setupThemeToggle() {
    const btn = document.getElementById('themeToggle');
    if (!btn) return;
    const sync = (isDark) => { btn.textContent = isDark ? '☀️' : '🌙'; };
    sync(document.documentElement.getAttribute('data-theme') === 'dark');
    btn.addEventListener('click', () => {
        const isDark = document.documentElement.getAttribute('data-theme') === 'dark';
        const next = isDark ? 'light' : 'dark';
        document.documentElement.setAttribute('data-theme', next);
        localStorage.setItem('theme', next);
        sync(next === 'dark');
    });
}

function setupPaletteToggle() {
    const btn = document.getElementById('paletteToggle');
    if (!btn) return;
    if (window.SITE_THEME && window.SITE_THEME.enablePaletteToggle === false) {
        btn.style.display = 'none';
        return;
    }
    const sync = () => {
        btn.textContent = '';
        const label = window.__paletteLabel ? window.__paletteLabel() : '';
        btn.title = label ? `Theme: ${label} — click to change` : 'Change color theme';
        btn.setAttribute('aria-label', label ? `Color theme: ${label}. Click to change.` : 'Change color theme');
    };
    sync();
    btn.addEventListener('click', () => {
        if (window.__cyclePalette) window.__cyclePalette();
        sync();
    });
}