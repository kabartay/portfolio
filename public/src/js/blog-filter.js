/* Tag filter for /blog. Builds the button row from the tag chips on the cards, so
   with JavaScript off every card stays visible and no buttons appear.
   Deep link: /blog#tag=mlops (the tag name lower-cased, non-alphanumerics as hyphens). */
(function () {
    'use strict';

    var grid = document.querySelector('.blog-grid');
    if (!grid) return;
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
    var names = [];
    cardTags.forEach(function (list) {
        list.forEach(function (t) { if (names.indexOf(t) === -1) names.push(t); });
    });
    if (!names.length) return;
    names.sort(function (a, b) { return a.localeCompare(b); });

    var row = document.createElement('div');
    row.className = 'tag-filter';
    row.setAttribute('role', 'group');
    row.setAttribute('aria-label', 'Filter posts by tag');
    var status = document.createElement('p');
    status.className = 'tag-filter-status';
    status.setAttribute('role', 'status');

    var buttons = [];
    function addButton(label, value) {
        var b = document.createElement('button');
        b.type = 'button';
        b.className = 'tag-filter-btn';
        b.textContent = label;
        b.setAttribute('aria-pressed', 'false');
        b.addEventListener('click', function () { select(value, true); });
        row.appendChild(b);
        buttons.push({ el: b, value: value });
    }
    addButton('All', '');
    names.forEach(function (n) { addButton(n, slug(n)); });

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

    grid.parentNode.insertBefore(row, grid);
    grid.parentNode.insertBefore(status, grid);
    window.addEventListener('hashchange', fromHash);
    fromHash();
})();
