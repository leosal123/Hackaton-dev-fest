import { animate, stagger } from 'animejs';
import { gsap } from 'gsap';

const slides = [...document.querySelectorAll('.slide')];
const navbar = document.querySelector('.navbar');
const steps = navbar.querySelector('.step-nav');
const count = navbar.querySelector('.slide-count');
const previous = navbar.querySelector('.prev');
const next = navbar.querySelector('.next');
const screen = document.querySelector('.screen-toggle');
const trigger = document.querySelector('.demo-trigger');
const result = document.querySelector('.demo-result');
const orbit = document.querySelector('#orbita');
const reduce = matchMedia('(prefers-reduced-motion: reduce)');
const pad = (number) => String(number).padStart(2, '0');
let current = -1;
let transition;
let reveal;
let scene;
let loadingScene = false;
let orbitAvailable = true;

const stepLinks = slides.map((slide, index) => {
  const step = document.createElement('a');
  step.href = `#${slide.id}`;
  step.textContent = pad(index + 1);
  step.setAttribute('aria-label', `Diapositiva ${index + 1}: ${slide.querySelector('h1, h2').innerText}`);
  steps.append(step);
  return step;
});

async function updateOrbit() {
  if (current !== 0 || reduce.matches || document.hidden) {
    scene?.pause();
    return;
  }
  if (scene) {
    scene.play();
    return;
  }
  if (loadingScene || !orbitAvailable) return;
  loadingScene = true;
  try {
    const { mountOrbit } = await import('./orbit.js');
    if (current === 0 && !reduce.matches && !document.hidden) {
      scene = mountOrbit(orbit);
      scene.play();
    }
  } catch {
    orbitAvailable = false;
  } finally {
    loadingScene = false;
  }
}

function finishTransition() {
  if (transition) {
    transition.progress(1).kill();
    transition = null;
  }
}

function render(index, { focus = false, motion = false } = {}) {
  if (index === current) return;
  const direction = index > current ? 1 : -1;
  finishTransition();
  current = index;
  for (const [i, slide] of slides.entries()) {
    slide.toggleAttribute('data-inactive', i !== index);
    if (i === index) stepLinks[i].setAttribute('aria-current', 'step');
    else stepLinks[i].removeAttribute('aria-current');
  }
  previous.disabled = index === 0;
  next.disabled = index === slides.length - 1;
  count.textContent = `${pad(index + 1)} / ${pad(slides.length)}`;
  if (focus) {
    slides[index].querySelector('h1, h2').focus({ preventScroll: true });
    window.scrollTo({ top: 0, behavior: 'instant' });
  }
  if (motion && !reduce.matches) {
    transition = gsap.fromTo(slides[index].querySelector('.frame'),
      { opacity: 0, x: direction * 22 },
      { opacity: 1, x: 0, duration: 0.32, ease: 'power2.out', clearProps: 'opacity,transform' });
  }
  void updateOrbit();
}

function navigate(index) {
  if (index < 0 || index >= slides.length || index === current) return;
  history.pushState(null, '', `#${slides[index].id}`);
  render(index, { focus: true, motion: true });
}

function hashIndex(hash = location.hash) {
  return slides.findIndex((slide) => `#${slide.id}` === hash);
}

function followHistory() {
  render(Math.max(0, hashIndex()), { focus: true });
}

document.addEventListener('click', (event) => {
  if (event.defaultPrevented || event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
  const href = event.target.closest('a')?.getAttribute('href');
  if (!href?.startsWith('#')) return;
  const index = hashIndex(href);
  if (index < 0) return;
  event.preventDefault();
  navigate(index);
});
previous.addEventListener('click', () => navigate(current - 1));
next.addEventListener('click', () => navigate(current + 1));
window.addEventListener('popstate', followHistory);
window.addEventListener('hashchange', followHistory);
document.addEventListener('keydown', (event) => {
  if (event.defaultPrevented || event.altKey || event.ctrlKey || event.metaKey || event.shiftKey) return;
  if (event.target.closest('input, textarea, select, [contenteditable="true"]')) return;
  const destination = {
    ArrowLeft: current - 1, ArrowRight: current + 1, Home: 0, End: slides.length - 1,
  }[event.key];
  if (!Number.isInteger(destination)) return;
  event.preventDefault();
  navigate(destination);
});

trigger.hidden = false;
result.setAttribute('data-collapsed', '');
trigger.addEventListener('click', () => {
  reveal?.revert();
  const open = result.hasAttribute('data-collapsed');
  result.toggleAttribute('data-collapsed', !open);
  trigger.setAttribute('aria-expanded', String(open));
  trigger.firstChild.textContent = open ? 'Ocultar resultado ' : 'Ver resultado ';
  if (open && !reduce.matches) {
    reveal = animate(result.children, {
      opacity: [0, 1], y: [10, 0], duration: 300, delay: stagger(75), ease: 'out(2)',
    });
  }
});

if (document.fullscreenEnabled && document.documentElement.requestFullscreen) {
  screen.hidden = false;
  screen.addEventListener('click', async () => {
    try {
      if (document.fullscreenElement) await document.exitFullscreen();
      else await document.documentElement.requestFullscreen();
    } catch {
      screen.hidden = true;
    }
  });
  document.addEventListener('fullscreenchange', () => {
    const enabled = Boolean(document.fullscreenElement);
    screen.setAttribute('aria-pressed', String(enabled));
    screen.setAttribute('aria-label', enabled ? 'Salir de pantalla completa' : 'Activar pantalla completa');
  });
}

reduce.addEventListener('change', () => {
  if (reduce.matches) {
    finishTransition();
    reveal?.revert();
  }
  void updateOrbit();
});
document.addEventListener('visibilitychange', updateOrbit);
document.documentElement.classList.add('js');
render(Math.max(0, hashIndex()));
navbar.hidden = false;
