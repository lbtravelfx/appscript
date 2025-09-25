(function () {
  const root = document.documentElement;
  const storedTheme = localStorage.getItem('budget-theme');
  const prefersDark = window.matchMedia('(prefers-color-scheme: dark)').matches;
  const initialTheme = storedTheme || (prefersDark ? 'dark' : 'light');
  setTheme(initialTheme);

  const toggleBtn = document.getElementById('theme-toggle');
  if (toggleBtn) {
    toggleBtn.addEventListener('click', () => {
      const newTheme = root.getAttribute('data-theme') === 'dark' ? 'light' : 'dark';
      setTheme(newTheme);
    });
  }

  function setTheme(theme) {
    root.setAttribute('data-theme', theme);
    document.body.dataset.theme = theme;
    localStorage.setItem('budget-theme', theme);
    updateLabel(theme);
  }

  function updateLabel(theme) {
    const label = document.querySelector('#theme-toggle .theme-label');
    if (!label) return;
    label.textContent = theme === 'dark' ? '🌙' : '🌞';
  }
})();
