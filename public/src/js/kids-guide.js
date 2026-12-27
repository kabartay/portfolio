/* Demos for /blog/programming-for-kids. Without this script every figure still shows its first state. */
(function () {
    'use strict';
    var $ = function (s, r) { return (r || document).querySelector(s); };
    var $$ = function (s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)); };
    var on = function (el, name, fn) { el.addEventListener(name, fn); };
    var demo = function (id, start) {
        var root = document.getElementById(id);
        if (!root) return;
        root.classList.add('kg-on');
        start(root);
    };
    var el = function (tag, text, cls) {
        var e = document.createElement(tag);
        if (text != null) e.textContent = text;
        if (cls) e.className = cls;
        return e;
    };

    /* Route picker */
    demo('kg-picker', function (root) {
        var box = $('.kg-answer', root);
        var LINKS = {
            minecraft: ['«Приключение с Minecraft»', 'https://studio.code.org/ru/courses/mc/units/1'],
            scratch: ['Scratch', 'https://scratch.mit.edu/'],
            python: ['«Поколение Python»', 'https://stepik.org/course/58852']
        };
        function route(age, exp) {
            if (exp === 'code') return [3, 'Выбери один проект и доведи до конца.', null, age === '9' ? 'Код пока храни в папках: GitHub разрешён с 13 лет.' : 'С 13 лет выкладывай код на GitHub.'];
            if (exp === 'blocks') return age === '9'
                ? [1, 'Сделай в Scratch игру по своей идее.', 'scratch', 'Когда в игре появятся счёт, цикл и условие, переходи к Python.']
                : [2, 'Блоки ты уже знаешь, пора писать код.', 'python', 'Проходи курс целиком, по 40-60 минут несколько раз в неделю.'];
            return age === '9'
                ? [0, 'Попробуй один вечер, без установки и регистрации.', 'minecraft', 'Понравилось? Дальше шаг 1, Scratch.']
                : [0, 'Реши первые задачи прямо в браузере.', 'python', age === '14' ? 'Понравилось? Иди на шаг 2 и двигайся быстрее, Scratch можно пропустить.' : 'Понравилось? Сразу иди на шаг 2, Scratch можно пропустить.'];
        }
        function show() {
            var r = route($('input[name=kg-age]:checked', root).value, $('input[name=kg-exp]:checked', root).value);
            box.className = 'kg-answer c' + r[0];
            box.textContent = '';
            var p = el('p'), a = el('a', 'Шаг ' + r[0]);
            a.href = '#step-' + r[0];
            p.append(el('strong', 'Твой старт: '), a, '. ' + r[1]);
            box.append(p);
            if (r[2]) {
                var q = el('p', 'Открой сегодня: '), b = el('a', LINKS[r[2]][0]);
                b.href = LINKS[r[2]][1]; b.target = '_blank'; b.rel = 'noopener noreferrer';
                q.append(b); box.append(q);
            }
            box.append(el('p', r[3], 'kg-mute'));
        }
        on(root, 'change', show); show();
    });

    /* Checklists, saved in this browser only */
    (function () {
        var KEY = 'kidsGuideChecks', saved = {};
        try { saved = JSON.parse(localStorage.getItem(KEY)) || {}; } catch (e) { saved = {}; }
        var lists = $$('.kg-check'), prog = $('#kg-progress');
        if (prog) prog.classList.add('kg-on');
        function paint() {
            var all = 0, done = 0;
            lists.forEach(function (list) {
                var boxes = $$('input', list), n = boxes.filter(function (b) { return b.checked; }).length;
                all += boxes.length; done += n;
                list.classList.toggle('is-done', n === boxes.length);
                var bar = $('#kg-prog-' + list.dataset.step);
                if (bar) { $('i', bar).style.width = 100 * n / boxes.length + '%'; $('span', bar).textContent = n + ' из ' + boxes.length; }
            });
            if (prog) $('output', prog).textContent = done + ' из ' + all;
        }
        lists.forEach(function (list) {
            $$('input', list).forEach(function (b) {
                b.checked = !!saved[b.id];
                on(b, 'change', function () {
                    if (b.checked) saved[b.id] = 1; else delete saved[b.id];
                    try { localStorage.setItem(KEY, JSON.stringify(saved)); } catch (e) { /* storage blocked: works until reload */ }
                    paint();
                });
            });
        });
        if (prog) on($('button', prog), 'click', function () {
            saved = {};
            try { localStorage.removeItem(KEY); } catch (e) { /* nothing stored */ }
            lists.forEach(function (l) { $$('input', l).forEach(function (b) { b.checked = false; }); });
            paint();
        });
        paint();
    })();

    /* Blocks and code: light the matching pair */
    demo('kg-blocks', function (root) {
        function light(k) { $$('[data-k]', root).forEach(function (e) { e.classList.toggle('is-lit', e.dataset.k === k); }); }
        ['mouseover', 'click'].forEach(function (n) { on(root, n, function (ev) { var t = ev.target.closest('[data-k]'); light(t ? t.dataset.k : ''); }); });
        on(root, 'mouseleave', function () { light(''); });
    });

    /* Line-by-line run */
    demo('kg-trace', function (root) {
        var grades = [5, 4, 3, 5], frames = [[-1, {}, '', 'Программа ещё не началась.']], total = 0, v = { grades: '[5, 4, 3, 5]' };
        var push = function (line, say, out) { frames.push([line, Object.assign({}, v), out || '', say]); };
        push(0, 'Создали список из четырёх оценок.');
        v.total = 0; push(1, 'Сумма пока ноль.');
        grades.forEach(function (g, i) {
            v.grade = g; push(2, 'Цикл взял оценку номер ' + (i + 1) + '.');
            total += g; v.total = total; push(3, 'Прибавили ' + g + ' к сумме.');
        });
        v.average = total / grades.length; push(4, 'Оценки кончились. Делим ' + total + ' на ' + grades.length + '.');
        push(5, 'Печатаем ответ.', String(v.average));
        var at = 0, lines = $$('.kg-code', root), dl = $('.kg-vars', root), next = $('[data-go="1"]', root), prev = $('[data-go="-1"]', root);
        function draw() {
            var f = frames[at];
            lines.forEach(function (l, i) { l.classList.toggle('is-now', i === f[0]); });
            dl.textContent = '';
            ['grades', 'total', 'grade', 'average'].forEach(function (k) { dl.append(el('dt', k), el('dd', k in f[1] ? String(f[1][k]) : 'пусто')); });
            $('.kg-say', root).textContent = f[3];
            $('.kg-out', root).textContent = f[2] || 'пока ничего';
            prev.disabled = at === 0; next.disabled = at === frames.length - 1;
        }
        $$('[data-go]', root).forEach(function (b) { on(b, 'click', function () { at = Math.max(0, Math.min(frames.length - 1, at + +b.dataset.go)); draw(); }); });
        on($('[data-reset]', root), 'click', function () { at = 0; draw(); });
        draw();
    });

    /* Halving search */
    demo('kg-search', function (root) {
        var input = $('input', root), strip = $('.kg-strip', root), log = $('.kg-log', root);
        function run() {
            var secret = +input.value, lo = 1, hi = 100, n = 0, mid;
            $('output', root).textContent = secret;
            log.textContent = '';
            while (lo <= hi) {
                mid = Math.floor((lo + hi) / 2); n++;
                var li = el('li'), verdict = mid === secret ? 'угадал!' : mid < secret ? 'больше' : 'меньше';
                li.append(el('span', n + '.'), el('span', 'Осталось от ' + lo + ' до ' + hi + '. Это ' + mid + '?'), el('strong', verdict));
                log.append(li);
                if (mid === secret) break;
                if (mid < secret) lo = mid + 1; else hi = mid - 1;
            }
            $('i', strip).style.cssText = 'left:' + (lo - 1) + '%;width:' + (hi - lo + 1) + '%';
            $('b', strip).style.left = 'calc(' + (secret - 0.5) + '% - 1px)';
            $('.kg-found', root).textContent = 'Попыток: ' + n + '. Перед последней попыткой оставалось чисел: ' + (hi - lo + 1) + '.';
        }
        on(input, 'input', run); run();
    });

    /* Page layers */
    demo('kg-layers', function (root) {
        var page = $('.kg-page', root), css = $('[data-l=css]', root), js = $('[data-l=js]', root), n = 0, msg = $('.kg-count', root);
        function paint() { page.classList.toggle('css', css.checked); if (!js.checked) { n = 0; msg.textContent = 'Нажатий: 0'; } }
        on(root, 'change', paint);
        on($('button', page), 'click', function () { if (js.checked) { n++; msg.textContent = 'Нажатий: ' + n; } });
        paint();
    });

    /* Request steps */
    demo('kg-request', function (root) {
        var at = 0, order = [0, 1, 2, 1, 0], nodes = $$('.kg-node', root), steps = $$('.kg-steps li', root);
        function draw() {
            nodes.forEach(function (x, i) { x.classList.toggle('is-now', i === order[at]); });
            steps.forEach(function (x, i) { x.classList.toggle('is-now', i === at); });
        }
        on($('button', root), 'click', function () { at = (at + 1) % order.length; draw(); });
        draw();
    });

    /* The Pygame example on a canvas: it draws only while something moves */
    demo('kg-game', function (root) {
        var c = $('canvas', root), g = c.getContext('2d'), x = 200, dir = 0, speed = 3, raf = 0, last = 0, score = 0, star = 320, r = $('input', root);
        function draw() {
            g.clearRect(0, 0, 400, 180);
            g.fillStyle = '#4cc36b'; g.fillRect(star - 8, 82, 16, 16);
            g.fillStyle = '#ffc800'; g.beginPath(); g.arc(x, 90, 20, 0, 7); g.fill();
            g.fillStyle = getComputedStyle(c).color; g.font = '16px sans-serif'; g.fillText('Счёт: ' + score, 12, 24);
        }
        function tick(t) {
            var dt = last ? Math.min(3, (t - last) / 16.7) : 1; last = t;
            x = Math.max(20, Math.min(380, x + dir * speed * dt));
            if (Math.abs(x - star) < 28) { score++; do { star = 30 + Math.random() * 340; } while (Math.abs(star - x) < 80); }
            draw();
            raf = dir ? requestAnimationFrame(tick) : 0;
        }
        function go(d) { dir = d; if (d && !raf) { last = 0; raf = requestAnimationFrame(tick); } }
        var keys = { ArrowLeft: -1, ArrowRight: 1 };
        on(c, 'keydown', function (e) { if (keys[e.key]) { e.preventDefault(); go(keys[e.key]); } });
        on(c, 'keyup', function (e) { if (keys[e.key] === dir) go(0); });
        on(c, 'blur', function () { go(0); });
        on(c, 'click', function () { c.focus(); });
        $$('[data-d]', root).forEach(function (b) {
            on(b, 'pointerdown', function () { go(+b.dataset.d); });
            ['pointerup', 'pointerleave', 'pointercancel', 'blur'].forEach(function (n) { on(b, n, function () { go(0); }); });
            on(b, 'keydown', function (e) { if (e.key === 'Enter' || e.key === ' ') go(+b.dataset.d); });
            on(b, 'keyup', function () { go(0); });
        });
        new MutationObserver(draw).observe(document.documentElement, { attributes: true, attributeFilter: ['data-theme', 'data-palette'] });
        on(r, 'input', function () { speed = +r.value; $$('.kg-speed', root).forEach(function (s) { s.textContent = speed; }); });
        draw();
    });

    /* Axis trick */
    demo('kg-axis', function (root) {
        var base = 0;
        on(root, 'click', function (e) {
            var b = e.target.closest('[data-base]'); if (!b) return;
            base = +b.dataset.base;
            $$('[data-base]', root).forEach(function (x) { x.setAttribute('aria-pressed', x === b); x.classList.toggle('kg-main', x === b); });
            root.classList.toggle('cut', !!base);
            $$('.kg-cols i, .kg-levels s', root).forEach(function (i) { i.style.setProperty('--v', (i.dataset.n - base) / (200 - base)); });
            $('.kg-say', root).textContent = base
                ? 'Ось начинается с 80. Апрельский столбик выше мартовского в 12 раз, хотя продаж больше всего в 2,2 раза.'
                : 'Ось начинается с нуля. Апрельский столбик выше мартовского в 2,2 раза, ровно как и продажи: 200 и 90.';
        });
    });

    /* Iris: be the decision tree */
    demo('kg-iris', function (root) {
        var D = [[1.4,0.2,0],[1.4,0.2,0],[1.3,0.2,0],[1.5,0.2,0],[1.4,0.2,0],[1.7,0.4,0],[1.4,0.3,0],[1.5,0.2,0],[1.4,0.2,0],[1.5,0.1,0],[1.5,0.2,0],[1.6,0.2,0],[1.4,0.1,0],[1.1,0.1,0],[1.2,0.2,0],[1.5,0.4,0],[1.3,0.4,0],[1.4,0.3,0],[1.7,0.3,0],[1.5,0.3,0],[1.7,0.2,0],[1.5,0.4,0],[1.0,0.2,0],[1.7,0.5,0],[1.9,0.2,0],[1.6,0.2,0],[1.6,0.4,0],[1.5,0.2,0],[1.4,0.2,0],[1.6,0.2,0],[1.6,0.2,0],[1.5,0.4,0],[1.5,0.1,0],[1.4,0.2,0],[1.5,0.2,0],[1.2,0.2,0],[1.3,0.2,0],[1.4,0.1,0],[1.3,0.2,0],[1.5,0.2,0],[1.3,0.3,0],[1.3,0.3,0],[1.3,0.2,0],[1.6,0.6,0],[1.9,0.4,0],[1.4,0.3,0],[1.6,0.2,0],[1.4,0.2,0],[1.5,0.2,0],[1.4,0.2,0],[4.7,1.4,1],[4.5,1.5,1],[4.9,1.5,1],[4.0,1.3,1],[4.6,1.5,1],[4.5,1.3,1],[4.7,1.6,1],[3.3,1.0,1],[4.6,1.3,1],[3.9,1.4,1],[3.5,1.0,1],[4.2,1.5,1],[4.0,1.0,1],[4.7,1.4,1],[3.6,1.3,1],[4.4,1.4,1],[4.5,1.5,1],[4.1,1.0,1],[4.5,1.5,1],[3.9,1.1,1],[4.8,1.8,1],[4.0,1.3,1],[4.9,1.5,1],[4.7,1.2,1],[4.3,1.3,1],[4.4,1.4,1],[4.8,1.4,1],[5.0,1.7,1],[4.5,1.5,1],[3.5,1.0,1],[3.8,1.1,1],[3.7,1.0,1],[3.9,1.2,1],[5.1,1.6,1],[4.5,1.5,1],[4.5,1.6,1],[4.7,1.5,1],[4.4,1.3,1],[4.1,1.3,1],[4.0,1.3,1],[4.4,1.2,1],[4.6,1.4,1],[4.0,1.2,1],[3.3,1.0,1],[4.2,1.3,1],[4.2,1.2,1],[4.2,1.3,1],[4.3,1.3,1],[3.0,1.1,1],[4.1,1.3,1],[6.0,2.5,2],[5.1,1.9,2],[5.9,2.1,2],[5.6,1.8,2],[5.8,2.2,2],[6.6,2.1,2],[4.5,1.7,2],[6.3,1.8,2],[5.8,1.8,2],[6.1,2.5,2],[5.1,2.0,2],[5.3,1.9,2],[5.5,2.1,2],[5.0,2.0,2],[5.1,2.4,2],[5.3,2.3,2],[5.5,1.8,2],[6.7,2.2,2],[6.9,2.3,2],[5.0,1.5,2],[5.7,2.3,2],[4.9,2.0,2],[6.7,2.0,2],[4.9,1.8,2],[5.7,2.1,2],[6.0,1.8,2],[4.8,1.8,2],[4.9,1.8,2],[5.6,2.1,2],[5.8,1.6,2],[6.1,1.9,2],[6.4,2.0,2],[5.6,2.2,2],[5.1,1.5,2],[5.6,1.4,2],[6.1,2.3,2],[5.6,2.4,2],[5.5,1.8,2],[4.8,1.8,2],[5.4,2.1,2],[5.6,2.4,2],[5.1,2.3,2],[5.1,1.9,2],[5.9,2.3,2],[5.7,2.5,2],[5.2,2.3,2],[5.0,1.9,2],[5.2,2.0,2],[5.4,2.3,2],[5.1,1.8,2]];
        var X = function (v) { return 50 + (v - 0.5) * 540 / 6.7; }, Y = function (v) { return 330 - v * 300 / 2.7; };
        var a = $('[data-t=len]', root), b = $('[data-t=wid]', root), dots = $$('circle', root), best = 0;
        function run() {
            var l = +a.value, w = +b.value, ok = 0;
            D.forEach(function (d, i) { var good = (d[0] < l ? 0 : d[1] < w ? 1 : 2) === d[2]; ok += good; dots[i].classList.toggle('bad', !good); });
            var v = $('.cut-v', root), h = $('.cut-h', root);
            v.setAttribute('x1', X(l)); v.setAttribute('x2', X(l));
            h.setAttribute('x1', X(l)); h.setAttribute('y1', Y(w)); h.setAttribute('y2', Y(w));
            best = Math.max(best, ok);
            $('.kg-len', root).textContent = l.toFixed(1).replace('.', ',');
            $('.kg-wid', root).textContent = w.toFixed(1).replace('.', ',');
            $('.kg-acc', root).textContent = 'Верно: ' + ok + ' из 150 (' + Math.round(ok / 1.5) + '%). Твой рекорд: ' + best + '.' + (ok >= 144 ? ' Это лучший возможный результат!' : '');
        }
        on(a, 'input', run); on(b, 'input', run);
        run();
    });

    /* Toy language model */
    demo('kg-lm', function (root) {
        var BASE = 'кот сидит на окне . кот смотрит на птицу . птица сидит на ветке . кот любит рыбу . птица любит зерно . кот спит на диване .';
        var next, first, sent, bars = $('.kg-next', root), line = $('.kg-sent', root), step = $('[data-step]', root);
        function train(text) {
            var w = text.toLowerCase().replace(/[.!?…]+/g, ' . ').replace(/[^\p{L}\p{N}.\s-]/gu, ' ').split(/\s+/).filter(Boolean);
            if (w[w.length - 1] !== '.') w.push('.');
            next = new Map();
            for (var i = 0; i < w.length - 1; i++) { if (!next.has(w[i])) next.set(w[i], []); next.get(w[i]).push(w[i + 1]); }
            first = w[0]; sent = [first]; draw();
        }
        var ended = function () { return sent[sent.length - 1] === '.' || sent.length > 25; };
        function draw() {
            var word = sent[sent.length - 1];
            line.textContent = sent.join(' ').replace(/ \./g, '.');
            bars.textContent = '';
            step.disabled = ended();
            if (ended()) { bars.append(el('p', 'Предложение закончено. Начни новое.', 'kg-mute')); return; }
            var list = next.get(word), count = new Map();
            list.forEach(function (x) { count.set(x, (count.get(x) || 0) + 1); });
            bars.append(el('p', 'После слова «' + word + '» бывает:', 'kg-mute'));
            Array.from(count).sort(function (p, q) { return q[1] - p[1]; }).slice(0, 6).forEach(function (p) {
                var row = el('div', null, 'kg-bar'), tr = el('div', null, 'kg-track'), i = el('i');
                i.style.setProperty('--v', p[1] / list.length);
                tr.append(i, el('b', Math.round(100 * p[1] / list.length) + '%'));
                row.append(el('span', p[0] === '.' ? 'точка' : p[0]), tr); bars.append(row);
            });
        }
        var add = function () { var l = next.get(sent[sent.length - 1]); sent.push(l[Math.floor(Math.random() * l.length)]); };
        on(step, 'click', function () { if (!ended()) { add(); draw(); } });
        on($('[data-all]', root), 'click', function () { sent = [first]; while (!ended()) add(); draw(); });
        on($('[data-new]', root), 'click', function () { sent = [first]; draw(); });
        on($('[data-train]', root), 'click', function () { var t = $('textarea', root).value.trim(); train(t && /[\p{L}\p{N}]/u.test(t) ? t : BASE); });
        train(BASE);
    });

    /* Language tabs */
    demo('kg-langs', function (root) {
        var tabs = $$('[role=tab]', root), panes = $$('.kg-pane', root);
        function pick(i, focus) {
            tabs.forEach(function (t, n) { t.setAttribute('aria-selected', n === i); t.tabIndex = n === i ? 0 : -1; panes[n].hidden = n !== i; });
            if (focus) tabs[i].focus();
        }
        tabs.forEach(function (t, i) {
            on(t, 'click', function () { pick(i); });
            on(t, 'keydown', function (e) {
                var d = { ArrowRight: 1, ArrowLeft: -1 }[e.key];
                if (d) { e.preventDefault(); pick((i + d + tabs.length) % tabs.length, true); }
            });
        });
        pick(0);
    });

    /* Bubble sort, one comparison at a time */
    demo('kg-sort', function (root) {
        var box = $('.kg-sort', root), say = $('.kg-say', root), one = $('[data-one]', root), run = $('[data-run]', root);
        var a = [5, 2, 8, 1, 6, 3, 7, 4], i, end, comps, swaps, swapped, timer = 0;
        function reset() { clearInterval(timer); timer = 0; i = 0; end = a.length - 1; comps = swaps = 0; swapped = false; draw(-1); say.textContent = 'Восемь чисел стоят вперемешку.'; }
        function draw(at) {
            $$('div', box).forEach(function (d, n) {
                d.firstChild.data = a[n]; $('i', d).style.setProperty('--v', a[n] / 8);
                d.className = n === at || (at >= 0 && n === at + 1) ? 'cmp' : n > end || end <= 0 ? 'ok' : '';
            });
            one.disabled = run.disabled = end <= 0;
        }
        function step() {
            if (end <= 0) return;
            var x = a[i], y = a[i + 1], at = i, sw = x > y;
            if (sw) { a[i] = y; a[i + 1] = x; swaps++; swapped = true; }
            comps++; i++;
            if (i >= end) { end = swapped ? end - 1 : 0; i = 0; swapped = false; }
            draw(end <= 0 ? -1 : at);
            say.textContent = end <= 0 ? 'Готово. Сравнений: ' + comps + ', обменов: ' + swaps + '.'
                : 'Сравнили ' + x + ' и ' + y + ': ' + (sw ? 'поменяли местами.' : 'порядок верный.') + ' Сравнений: ' + comps + '.';
            if (end <= 0) { clearInterval(timer); timer = 0; }
        }
        on(one, 'click', function () { clearInterval(timer); timer = 0; step(); });
        on(run, 'click', function () { if (!timer) timer = setInterval(step, 220); });
        on($('[data-mix]', root), 'click', function () {
            for (var n = a.length - 1; n > 0; n--) { var j = Math.floor(Math.random() * (n + 1)), t = a[n]; a[n] = a[j]; a[j] = t; }
            reset();
        });
        reset();
    });

    /* Copy button on every code window */
    $$('.kg-win').forEach(function (w) {
        if (w.classList.contains('out') || !navigator.clipboard) return;
        var b = el('button', 'Копировать'); b.type = 'button';
        on(b, 'click', function () {
            navigator.clipboard.writeText($('code', w).textContent.replace(/\n$/, '')).then(function () { b.textContent = 'Скопировано'; }, function () { b.textContent = 'Не вышло'; });
            setTimeout(function () { b.textContent = 'Копировать'; }, 1600);
        });
        $('.kg-win-top', w).append(b);
    });

    /* Open or close every toggle at once; printing opens them all */
    demo('kg-all', function (root) {
        var b = $('button', root), all = function (o) { $$('.post-body details.post-details').forEach(function (d) { d.open = o; }); };
        on(b, 'click', function () {
            var o = b.getAttribute('aria-pressed') !== 'true';
            all(o); b.setAttribute('aria-pressed', o); b.textContent = o ? 'Свернуть все блоки' : 'Раскрыть все блоки';
        });
        on(window, 'beforeprint', function () { all(true); });
    });

    /* Growth chart: read the three lines at one size */
    demo('kg-bigo', function (root) {
        var r = $('input', root);
        on(r, 'input', function () {
            var n = +r.value, x = 60 + n * 26;
            $('output', root).textContent = n;
            $('.now', root).setAttribute('d', 'M' + x + ' 30 V270');
            $('.kg-say', root).textContent = 'Двоичный поиск: ' + n.toString(2).length + '. Перебор: ' + n + '. Каждый с каждым: ' + n * (n - 1) / 2 + '.';
        });
    });

    /* Quiz: the first answer to each question counts */
    ['kg-quiz1', 'kg-quiz2', 'kg-quiz3', 'kg-quizai'].forEach(function (id) { demo(id, function (root) {
        var right = 0, done = 0, total = $$('.kg-q', root).length;
        on(root, 'change', function (e) {
            var q = e.target.closest('.kg-q');
            if (!q || q.classList.contains('done')) return;
            q.classList.add('done'); done++; right += +e.target.value;
            $$('input', q).forEach(function (i) { i.disabled = true; if (i.checked || i.value === '1') i.dataset.r = i.value; });
            $('.kg-score', root).textContent = 'Верно: ' + right + ' из ' + done + (done === total ? right === total ? '. Отлично, всё правильно!' : id === 'kg-quiz2' ? '. Запусти программы, где ответ не совпал, и проверь.' : '. Перечитай пояснения и попробуй ещё раз завтра.' : '.');
        });
    }); });

    /* Colour mixer */
    demo('kg-rgb', function (root) {
        var r = $$('input', root);
        on(root, 'input', function () {
            var c = 'rgb(' + r.map(function (i) { return i.value; }).join(', ') + ')';
            r.forEach(function (i) { $('output', i.parentNode).textContent = i.value; });
            $('.kg-swatch', root).style.background = c; $('.kg-css', root).textContent = c;
        });
    });

    /* Robot: write the whole program first, then run it */
    demo('kg-robot', function (root) {
        var box = $('.kg-board', root), list = $('.kg-prog-list', root), say = $('.kg-say', root), go = $('[data-go]', root);
        var L = box.dataset.levels.split('|'), T = box.dataset.tips.split('|'), D = [[1, 0], [0, 1], [-1, 0], [0, -1]], A = '▶▼◀▲', N = { f: 'вперёд', l: 'налево', r: 'направо' };
        var level = 0, map, me, prog = [], timer = 0;
        function draw(hit) {
            box.textContent = ''; box.style.setProperty('--w', map[0].length);
            map.forEach(function (row, y) { row.split('').forEach(function (ch, x) {
                var here = me.x === x && me.y === y;
                box.append(el('i', here ? A[me.d] : ch === 'F' ? '⚑' : '', here ? hit ? 'hit' : 'me' : ch === '#' ? 'w' : ch === 'F' ? 'f' : ''));
            }); });
        }
        function show() { list.textContent = ''; prog.forEach(function (c) { list.append(el('li', N[c])); }); }
        function home() { clearInterval(timer); timer = 0; map = L[level].split('/'); me = { x: 0, y: 0, d: 0 }; go.disabled = false; draw(); }
        function load() { prog = []; home(); show(); say.textContent = 'Уровень ' + (level + 1) + ' из ' + L.length + '. ' + T[level]; }
        function run() {
            home(); if (!prog.length) { say.textContent = 'Программа пустая. Добавь первую команду.'; return; }
            var i = 0; go.disabled = true;
            timer = setInterval(function () {
                $$('li', list).forEach(function (li, n) { li.classList.toggle('on', n === i); });
                var c = prog[i++];
                if (c === 'f') {
                    var x = me.x + D[me.d][0], y = me.y + D[me.d][1], ch = (map[y] || '')[x];
                    if (!ch || ch === '#') { draw(true); say.textContent = 'Команда ' + i + ' привела в стену. Исправь программу и запусти снова.'; return stop(); }
                    me.x = x; me.y = y;
                } else me.d = (me.d + (c === 'r' ? 1 : 3)) % 4;
                draw();
                if (map[me.y][me.x] === 'F') { say.textContent = 'Готово! Команд: ' + prog.length + '.' + (level < L.length - 1 ? ' Попробуй следующий уровень.' : ' Все уровни пройдены.'); return stop(); }
                if (i >= prog.length) { say.textContent = 'Команды закончились, а флажок ещё не рядом. Добавь недостающие.'; stop(); }
            }, 320);
        }
        function stop() { clearInterval(timer); timer = 0; go.disabled = false; }
        on(root, 'click', function (e) {
            var b = e.target.closest('button'); if (!b) return; var d = b.dataset;
            if (d.c) { if (timer) return; if (prog.length < 30) prog.push(d.c); home(); show(); }
            else if ('go' in d) run();
            else if ('undo' in d) { prog.pop(); home(); show(); }
            else if ('clear' in d) load();
            else if ('next' in d) { level = (level + 1) % L.length; load(); }
        });
        load();
    });

    /* Eight lamps are one byte */
    demo('kg-lamps', function (root) {
        var B = $$('.kg-lamps button', root), say = $('.kg-say', root), goal = 0;
        function show() {
            var n = 0, bits = ''; B.forEach(function (b) { var o = b.getAttribute('aria-pressed') === 'true'; n += o ? +b.dataset.v : 0; bits += o ? 1 : 0; });
            say.textContent = goal ? n === goal ? 'Верно, это ' + goal + '! Запись: ' + bits + '.' : 'Собери ' + goal + '. Сейчас горит ' + n + (n < goal ? ', нужно больше.' : ', нужно меньше.') : 'Сейчас горит ' + n + '. Компьютер запишет ' + bits + '.';
            if (goal && n === goal) goal = 0;
        }
        B.forEach(function (b) { on(b, 'click', function () { b.setAttribute('aria-pressed', b.getAttribute('aria-pressed') !== 'true'); show(); }); });
        function off() { B.forEach(function (b) { b.setAttribute('aria-pressed', false); }); show(); }
        on($('[data-new]', root), 'click', function () { goal = 1 + Math.floor(Math.random() * 255); off(); });
        on($('[data-off]', root), 'click', off);
    });

    /* Turtle: the figure is scaled so that every pattern fits the frame */
    demo('kg-turtle', function (root) {
        var an = $('#kg-an', root), st = $('#kg-st', root), path = $('path', root);
        function draw() {
            var a = 0, x = 0, y = 0, P = [[0, 0]], n = +st.value;
            for (var i = 0; i < n; i++) { x += i * 4 * Math.cos(a); y -= i * 4 * Math.sin(a); a += an.value * Math.PI / 180; P.push([x, y]); }
            var X = P.map(function (p) { return p[0]; }), Y = P.map(function (p) { return p[1]; }), x0 = Math.min.apply(0, X), x1 = Math.max.apply(0, X), y0 = Math.min.apply(0, Y), y1 = Math.max.apply(0, Y);
            var k = Math.min(3, 370 / Math.max(1, x1 - x0), 270 / Math.max(1, y1 - y0));
            path.setAttribute('d', 'M' + P.map(function (p) { return (200 + (p[0] - (x0 + x1) / 2) * k).toFixed(1) + ' ' + (150 + (p[1] - (y0 + y1) / 2) * k).toFixed(1); }).join(' L'));
            an.parentNode.querySelector('output').textContent = $('.an', root).textContent = an.value;
            st.parentNode.querySelector('output').textContent = $('.st', root).textContent = st.value;
        }
        on(root, 'input', draw);
        on(root, 'click', function (e) { var b = e.target.closest('[data-a]'); if (b) { an.value = b.dataset.a; draw(); } });
        draw();
    });

    /* Caesar cipher */
    demo('kg-cipher', function (root) {
        var A = 'абвгдеёжзийклмнопрстуфхцчшщъыьэюя', m = $('#kg-msg', root), s = $('#kg-sh', root);
        on(root, 'input', function () {
            $('output', root).textContent = s.value;
            $('.kg-sent', root).textContent = m.value.toLowerCase().replace(/[а-яё]/g, function (c) { return A[(A.indexOf(c) + +s.value) % 33]; });
        });
    });

    /* Task bank */
    demo('kg-tasks', function (root) {
        var all = $$('.kg-task', root), F = $$('[data-f]', root), lv = '';
        F.forEach(function (b) { on(b, 'click', function () {
            lv = b.dataset.f; F.forEach(function (x) { x.setAttribute('aria-pressed', x === b); });
            all.forEach(function (t) { t.hidden = !!lv && t.dataset.lv !== lv; });
        }); });
        on($('[data-rand]', root), 'click', function () {
            var L = all.filter(function (t) { return !t.hidden && !t.open; }), t = L[Math.floor(Math.random() * L.length)];
            all.forEach(function (x) { x.open = x === t; });
            if (t) { t.scrollIntoView({ block: 'nearest' }); $('summary', t).focus({ preventScroll: true }); }
        });
    });
})();
