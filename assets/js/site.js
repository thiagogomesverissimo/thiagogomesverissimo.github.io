(function () {
  // Tema claro/escuro
  var root = document.documentElement;
  var toggle = document.querySelector('.theme-toggle');
  if (toggle) {
    toggle.addEventListener('click', function () {
      var current = root.getAttribute('data-theme') ||
        (window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light');
      var next = current === 'dark' ? 'light' : 'dark';
      root.setAttribute('data-theme', next);
      try { localStorage.setItem('theme', next); } catch (e) {}
    });
  }

  // Filtro por seção
  document.querySelectorAll('[data-filter]').forEach(function (input) {
    var section = document.getElementById(input.getAttribute('data-filter'));
    if (!section) return;
    var noResults = section.querySelector('.no-results');
    var normalize = function (s) {
      return s.toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '');
    };
    input.addEventListener('input', function () {
      var q = normalize(input.value.trim());
      var visible = 0;
      section.querySelectorAll('[data-item]').forEach(function (el) {
        var match = !q || normalize(el.textContent).indexOf(q) !== -1;
        el.classList.toggle('hidden', !match);
        if (match) visible++;
      });
      section.querySelectorAll('.year-group').forEach(function (g) {
        g.classList.toggle('hidden', !g.querySelector('[data-item]:not(.hidden)'));
      });
      if (noResults) noResults.classList.toggle('show', visible === 0);
    });
  });
})();
