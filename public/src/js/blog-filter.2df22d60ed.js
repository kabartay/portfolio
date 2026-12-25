/* Tag filter for /blog. The button row is in the page (scripts/build_blog_grid.py writes it);
   this file makes it work. With JavaScript off the page hides the row and shows every card.
   Deep link: /blog#tag=mlops (the tag name lower-cased, non-alphanumerics as hyphens). */
(function () {
    'use strict';

    var row = document.querySelector('.tag-filter');
    var status = document.querySelector('.tag-filter-status');
    if (!row || !status) return;
    var cards = Array.prototype.slice.call(document.querySelectorAll('.blog-card'));
    var more = document.querySelector('.blog-more');
    var moreWasOpen = more ? more.open : false;

    function slug(value) {
        return value.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-+|-+$/g, '');
    }

    var cardTags = cards.map(function (card) {
        return Array.prototype.map.call(card.querySelectorAll('.tag-list li'), function (li) {
            return li.textContent.trim();
        });
    });
    var buttons = Array.prototype.map.call(row.querySelectorAll('.tag-filter-btn'), function (el, i) {
        var value = i === 0 ? '' : slug(el.textContent);   // the first button is "All"
        el.addEventListener('click', function () { select(value, true); });
        return { el: el, value: value };
    });

    function select(value, updateHash) {
        if (!buttons.some(function (b) { return b.value === value; })) value = '';
        var shown = 0;
        cards.forEach(function (card, i) {
            var match = !value || cardTags[i].some(function (t) { return slug(t) === value; });
            card.hidden = !match;
            if (match) shown += 1;
        });
        if (more) {
            // While filtering, older posts join the list instead of sitting behind the disclosure.
            if (value && !more.classList.contains('is-filtering')) moreWasOpen = more.open;
            more.classList.toggle('is-filtering', !!value);
            more.open = value ? true : moreWasOpen;
            more.hidden = !!value && !more.querySelector('.blog-card:not([hidden])');
        }
        buttons.forEach(function (b) {
            b.el.setAttribute('aria-pressed', b.value === value ? 'true' : 'false');
        });
        status.textContent = value ? shown + (shown === 1 ? ' post shown' : ' posts shown') : '';
        if (updateHash && window.history && history.replaceState) {
            history.replaceState(null, '', value ? '#tag=' + value : location.pathname + location.search);
        }
    }

    function fromHash() {
        var m = /^#tag=([a-z0-9-]+)$/.exec(location.hash);
        select(m ? m[1] : '', false);
    }

    window.addEventListener('hashchange', fromHash);
    fromHash();
})();
