// Opens the site navigation on small screens. Desktop CSS shows the links either way.
class MobileNavigation {
  constructor(button, panel) {
    this.button = button;
    this.panel = panel;
    this.desktop = window.matchMedia('(min-width: 768px)');
    this.sync();
    this.desktop.addEventListener('change', () => this.sync());
    this.button.addEventListener('click', () => this.toggle());
  }

  sync() {
    if (this.desktop.matches) {
      this.panel.classList.add('is-open');
      this.button.setAttribute('aria-expanded', 'true');
      return;
    }
    this.panel.classList.remove('is-open');
    this.button.setAttribute('aria-expanded', 'false');
  }

  toggle() {
    if (this.desktop.matches) {
      return;
    }
    const open = this.button.getAttribute('aria-expanded') !== 'true';
    this.button.setAttribute('aria-expanded', String(open));
    this.panel.classList.toggle('is-open', open);
  }
}

const navButton = document.querySelector('[data-nav-toggle]');
const navPanel = document.getElementById('site-nav-panel');
if (navButton && navPanel) {
  new MobileNavigation(navButton, navPanel);
}
