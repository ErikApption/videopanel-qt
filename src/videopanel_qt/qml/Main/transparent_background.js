(function() {
    var css =
        '::view-transition { display: none !important; } ' +
        ':root { ' +
        '  --primary-background-color: transparent !important; ' +
        '  view-transition-name: none !important; ' +
        '} ' +
        'html, body { ' +
        '  --primary-background-color: transparent !important; ' +
        '  background-color: transparent !important; ' +
        '  background: transparent !important; ' +
        '}';

    var style = document.createElement('style');
    style.type = 'text/css';
    style.appendChild(document.createTextNode(css));
    document.head.appendChild(style);

    // Prevent View Transition API errors by stubbing startViewTransition
    if (document.startViewTransition) {
        document.startViewTransition = function(callback) {
            if (typeof callback === 'function') {
                callback();
            }
            return {
                finished: Promise.resolve(),
                ready: Promise.resolve(),
                updateCallbackDone: Promise.resolve(),
                skipTransition: function() {}
            };
        };
    }
})();
