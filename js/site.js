// Links marked with data-coming-soon are placeholders: instead of
// following the link they show a short popup with the attribute's text.
(function () {
    var popup = null;
    var timer = null;

    function hide() {
        clearTimeout(timer);
        if (popup) {
            popup.remove();
            popup = null;
        }
    }

    function show(text) {
        hide();
        popup = document.createElement('div');
        popup.className = 'popup';
        popup.setAttribute('role', 'alert');
        popup.textContent = text;
        popup.addEventListener('click', hide);
        document.body.appendChild(popup);
        timer = setTimeout(hide, 3000);
    }

    document.querySelectorAll('[data-coming-soon]').forEach(function (link) {
        link.addEventListener('click', function (event) {
            event.preventDefault();
            show(link.getAttribute('data-coming-soon'));
        });
    });

    document.addEventListener('keydown', function (event) {
        if (event.key === 'Escape') {
            hide();
        }
    });
})();
