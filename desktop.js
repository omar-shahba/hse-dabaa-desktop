/* =========================================================
   نسخة اللاب — تحسينات سطح المكتب
   ما بيمسّش أي بيانات ولا أي كود في نسخة الموبايل.
   ========================================================= */
(function () {
    'use strict';

    function screenEl() { return document.querySelector('main.screen'); }

    /* 1) التمرير: التطبيق بيحرّك النافذة، والمحتوى هنا في صندوق لوحده */
    function toTop() { var s = screenEl(); if (s) s.scrollTop = 0; }
    window.addEventListener('hashchange', function () { toTop(); setTimeout(toTop, 80); });

    /* 2) علامة النسخة في الفوتر */
    function markVersion() {
        var f = document.querySelector('.foot span');
        if (!f) return;
        var t = (f.textContent || '').trim();
        if (/^v\d/i.test(t)) f.textContent = 'نسخة اللاب · ' + t;
    }
    var pending = false;
    var mo = new MutationObserver(function () {
        if (pending) return;
        pending = true;
        requestAnimationFrame(function () { pending = false; markVersion(); });
    });
    if (document.body) mo.observe(document.body, { childList: true, subtree: true });

    /* 3) لوحة المفاتيح */
    function visibleFields() {
        var sel = 'main.screen input:not([type=file]):not([type=checkbox]):not([type=radio]),' +
                  'main.screen select, main.screen textarea';
        return Array.prototype.slice.call(document.querySelectorAll(sel)).filter(function (el) {
            return !el.disabled && !el.readOnly && el.offsetParent !== null;
        });
    }

    function primaryAction() {
        var b = document.querySelector('main.screen .quick .btn.primary') ||
                document.querySelector('main.screen .btn.primary');
        return (b && !b.disabled) ? b : null;
    }

    document.addEventListener('keydown', function (e) {
        var t = e.target || {};

        /* Ctrl/Cmd + Enter = احفظ */
        if ((e.ctrlKey || e.metaKey) && e.key === 'Enter') {
            var b = primaryAction();
            if (b) { e.preventDefault(); b.click(); }
            return;
        }

        /* Enter في خانة كتابة = انقل للخانة اللي بعدها */
        if (e.key === 'Enter' && !e.shiftKey && !e.ctrlKey && !e.metaKey && !e.altKey) {
            if (t.tagName === 'INPUT') {
                var fields = visibleFields();
                var i = fields.indexOf(t);
                if (i > -1 && fields[i + 1]) { e.preventDefault(); fields[i + 1].focus(); }
            }
            return;
        }

        /* Alt + سهم تحت/فوق = تنقّل بين الشاشات */
        if (e.altKey && (e.key === 'ArrowDown' || e.key === 'ArrowUp')) {
            var links = Array.prototype.slice.call(document.querySelectorAll('.tabs a'));
            if (!links.length) return;
            var cur = -1;
            links.forEach(function (a, n) { if (a.classList.contains('is-on')) cur = n; });
            var next = links[cur + (e.key === 'ArrowDown' ? 1 : -1)];
            if (next) {
                e.preventDefault();
                location.hash = next.getAttribute('href') || '#/';
            }
        }
    }, true);
})();
