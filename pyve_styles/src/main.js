import './main.css'
import 'aos/dist/aos.css'
import 'animate.css'
import './motion.css'
import AOS from 'aos'

// Opens the site navigation on small screens. Desktop CSS shows the links either way.
class MobileNavigation {
  constructor(button, panel) {
    this.button = button
    this.panel = panel
    this.desktop = window.matchMedia('(min-width: 768px)')
    this.sync()
    this.desktop.addEventListener('change', () => this.sync())
    this.button.addEventListener('click', () => this.toggle())
  }

  sync() {
    if (this.desktop.matches) {
      this.panel.classList.add('is-open')
      this.button.setAttribute('aria-expanded', 'true')
      return
    }
    this.panel.classList.remove('is-open')
    this.button.setAttribute('aria-expanded', 'false')
  }

  toggle() {
    if (this.desktop.matches) {
      return
    }
    const open = this.button.getAttribute('aria-expanded') !== 'true'
    this.button.setAttribute('aria-expanded', String(open))
    this.panel.classList.toggle('is-open', open)
  }
}

const navButton = document.querySelector('[data-nav-toggle]')
const navPanel = document.getElementById('site-nav-panel')
if (navButton && navPanel) {
  new MobileNavigation(navButton, navPanel)
}

// Same background colors as tailwind.custom.css. The head script uses them too,
// because it has to run before this file loads.
const THEME_COLOR_LIGHT = '#F8FAFC'
const THEME_COLOR_DARK = '#0B1726'

// Remembers the light or dark choice and keeps the header buttons in sync.
class ThemeToggle {
  constructor(buttons) {
    this.buttons = Array.from(buttons)
    this.root = document.documentElement
    this.buttons.forEach((button) => {
      button.addEventListener('click', () => this.flip())
    })
    this.sync()
  }

  isDark() {
    return this.root.classList.contains('dark')
  }

  sync() {
    const dark = this.isDark()
    this.buttons.forEach((button) => {
      button.setAttribute('aria-pressed', dark ? 'true' : 'false')
      const label = button.getAttribute(dark ? 'data-label-dark' : 'data-label-light')
      if (label) {
        button.setAttribute('aria-label', label)
      }
    })
    const themeColor = document.querySelector('meta[name="theme-color"]')
    if (themeColor) {
      themeColor.setAttribute('content', dark ? THEME_COLOR_DARK : THEME_COLOR_LIGHT)
    }
  }

  flip() {
    const next = this.isDark() ? 'light' : 'dark'
    this.root.classList.toggle('dark', next === 'dark')
    try {
      localStorage.setItem(ThemeToggle.STORAGE_KEY, next)
    } catch (error) {
      // Private browsing can refuse storage. The choice still applies for this visit.
    }
    this.sync()
  }
}

ThemeToggle.STORAGE_KEY = 'pyve-theme'

const themeButtons = document.querySelectorAll('[data-theme-toggle]')
if (themeButtons.length) {
  new ThemeToggle(themeButtons)
}

// One short fade as a section enters. Nothing loops, and a reduced-motion
// preference leaves the page still. The ready class is what lets the CSS
// hide off-screen sections only after this has run.
class PageMotion {
  constructor() {
    this.media = window.matchMedia('(prefers-reduced-motion: reduce)')
    if (this.media.matches) {
      return
    }
    AOS.init({
      duration: PageMotion.DURATION,
      easing: 'ease-out-cubic',
      once: true,
      offset: PageMotion.OFFSET,
    })
    document.documentElement.classList.add('aos-ready')
  }
}

PageMotion.DURATION = 480
PageMotion.OFFSET = 24

new PageMotion()
