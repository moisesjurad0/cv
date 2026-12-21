/* Full profile tools: character counters, Copy buttons and the work view (#edit).
   The counter counts UTF-16 units (String.length), the way LinkedIn's editor does.
   Copy puts the exact text of the field on the clipboard: the textContent of the <pre>, with its line breaks. */
(function () {
  'use strict';

  function count(text) { return text.length; }
  function label(n, max, confirmed) { return n + ' / ' + (confirmed ? '' : '~') + max; }
  function isOver(n, max) { return n > max; }

  var api = { count: count, label: label, isOver: isOver };
  if (typeof module === 'object' && module.exports) { module.exports = api; return; }

  function setMode() {
    document.documentElement.setAttribute('data-mode', location.hash === '#edit' ? 'edit' : 'clean');
  }
  window.addEventListener('hashchange', setMode);
  setMode();

  Array.prototype.forEach.call(document.querySelectorAll('.field[data-max]'), function (field) {
    var counter = field.querySelector('[data-counter]');
    if (!counter) { return; }
    var text = field.querySelector('.field-text');
    var n = text ? count(text.textContent) : parseInt(field.getAttribute('data-count'), 10);
    var max = parseInt(field.getAttribute('data-max'), 10);
    counter.textContent = label(n, max, field.getAttribute('data-confirmed') === 'true');
    if (isOver(n, max)) { counter.classList.add('over'); }
  });

  document.addEventListener('click', function (event) {
    var button = event.target.closest ? event.target.closest('button.copy') : null;
    if (!button) { return; }
    var target = document.getElementById(button.getAttribute('data-copy'));
    if (!target) { return; }
    var done = function (text) {
      var before = button.textContent;
      button.textContent = text;
      setTimeout(function () { button.textContent = before; }, 1500);
    };
    navigator.clipboard.writeText(target.textContent).then(
      function () { done('Copied'); },
      function () {
        window.getSelection().selectAllChildren(target);
        done('Press Ctrl+C');
      }
    );
  });
}());
