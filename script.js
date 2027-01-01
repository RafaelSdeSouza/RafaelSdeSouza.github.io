function initialiseNavigation() {
  const button = document.querySelector(".nav-toggle");
  const nav = document.querySelector(".site-nav");
  if (!button || !nav) return;

  button.addEventListener("click", () => {
    const open = button.getAttribute("aria-expanded") !== "true";
    button.setAttribute("aria-expanded", String(open));
  });

  document.addEventListener("keydown", event => {
    if (event.key === "Escape" && button.getAttribute("aria-expanded") === "true") {
      button.setAttribute("aria-expanded", "false");
      button.focus();
    }
  });
}

function initialisePublications() {
  const list = document.querySelector("[data-publication-list]");
  if (!list) return;

  const rows = [...list.querySelectorAll(".publication-row")];
  const input = document.querySelector("[data-publication-search]");
  const count = document.querySelector("[data-publication-count]");
  const empty = list.querySelector("[data-publication-empty]");
  const buttons = [...document.querySelectorAll("[data-publication-filter]")];
  const filterLinks = [...document.querySelectorAll("[data-set-filter]")];
  let filter = "all";
  const theme = document.getElementById("topic-filter");
  const params = new URLSearchParams(location.search);
  theme.parentElement.hidden = false;
  if ([...theme.options].some(o => o.value === params.get("topic"))) theme.value = params.get("topic");
  theme.addEventListener("change", () => {
    const url = new URL(location.href);
    if (theme.value) url.searchParams.set("topic", theme.value);
    else url.searchParams.delete("topic");
    history.replaceState(null, "", url);
    render();
  });
  document.getElementById("reset-filters").addEventListener("click",()=>{
    input.value = ""; theme.value = "";
    theme.dispatchEvent(new Event("change")); setFilter("all");
  });

  const render = () => {
    const query = (input?.value || "").trim().toLowerCase();
    let visible = 0;

    rows.forEach(row => {
      const facets = (row.dataset.facets || "").split(/\s+/);
      const matchesFilter = filter === "all"
        || (filter === "first-author" ? row.dataset.firstAuthor === "true" : facets.includes(filter));
      const matchesSearch = !query || (row.dataset.search || "").includes(query);
      const matchesTopic = !theme.value || row.dataset.topics.split(" ").includes(theme.value);
      row.hidden = !(matchesFilter && matchesSearch && matchesTopic);
      if (!row.hidden) visible += 1;
    });

    if (count) count.textContent = `Showing ${visible} of ${rows.length} records`;
    if (empty) empty.hidden = visible !== 0;
  };

  const setFilter = next => {
    filter = next;
    buttons.forEach(button => {
      button.setAttribute("aria-pressed", String(button.dataset.publicationFilter === filter));
    });
    render();
  };

  input?.addEventListener("input", render);
  buttons.forEach(button => button.addEventListener("click", () => {
    setFilter(button.dataset.publicationFilter);
  }));
  filterLinks.forEach(link => link.addEventListener("click", event => {
    event.preventDefault();
    setFilter(link.dataset.setFilter);
    document.querySelector("#publication-list")?.scrollIntoView();
  }));

  render();
}

document.addEventListener("DOMContentLoaded", () => {
  initialiseNavigation();
  initialisePublications();
});

const search = document.querySelector("#soft-filter");
if (search) {
  const software = [...document.querySelectorAll(".software-row")];
  search.parentElement.hidden = false;
  const update = () => {
    const phrase = search.value.toLowerCase().trim();
    software.forEach(item => { item.hidden = !item.textContent.toLowerCase().includes(phrase); });
    search.nextElementSibling.textContent = software.filter(item => !item.hidden).length + " of " + software.length + " projects";
  };
  search.addEventListener("input", update);
  window.addEventListener("hashchange", () => { search.value = ""; update(); document.getElementById(location.hash.slice(1))?.scrollIntoView(); });
  update();
}

function setupObservations(){
  const dialog = document.getElementById("compare");
  const open = document.querySelector("[data-compare]");
  if (!dialog || !open || typeof dialog.showModal !== "function") return;
  open.hidden = false;
  const slider = dialog.querySelector("input");
  const split = () => {
    slider.parentElement.style.setProperty('--split', slider.value + '%');
    slider.setAttribute('aria-valuetext', slider.value + '% Hubble, ' + (100 - Number(slider.value)) + '% Webb');
  };
  slider.addEventListener("input",split);
  split();
  open.addEventListener("click",() => {
    dialog.showModal();
    slider.focus({preventScroll:true});
  });
  dialog.querySelector("[data-close]").addEventListener("click",()=>dialog.close());
  dialog.addEventListener("click",e=>{
    if(e.target !== dialog)return;
    const r=dialog.getBoundingClientRect();
    if (e.clientX<r.left || e.clientX>r.right || e.clientY<r.top || e.clientY>r.bottom)dialog.close();
  });
}
setupObservations();

function setupDepth() {
  const figure = document.getElementById("depth");
  if (!figure) return;
  const controls = figure.querySelector(".depth-controls");
  const pictures = [...figure.querySelectorAll("[data-shape]")];
  const buttons = [...controls.querySelectorAll("button")];
  const explanation = figure.querySelector("figcaption span");
  const captions = {
    "1": "The outline stays fixed. With only the left centre, points on the right now fall on its outer contours.",
    "2": explanation.textContent
  };
  buttons.forEach(button => button.addEventListener("click", () => {
    const count = button.dataset.centres;
    buttons.forEach(b => b.setAttribute("aria-pressed", String(b === button)));
    pictures.forEach(p => p.setAttribute("aria-hidden", String(p.dataset.shape !== count)));
    explanation.textContent = captions[count];
  }));
  controls.hidden = false;
}
setupDepth();

// The text and linked paper change together. An explicit choice stops rotation.
function setupResearchGallery() {
  const gallery = document.querySelector('#home.night');
  if (!gallery) return;
  const controls = gallery.querySelector('.plate-controls');
  const slides = [...gallery.querySelectorAll('.sky-plate')];
  const notes = [...gallery.querySelectorAll('.plate-note')];
  if (!controls || slides.length < 2 || slides.length !== notes.length) return;
  const switcher = controls.querySelector('[data-rotation]');
  const strip = gallery.querySelector('.plate-strip');
  const caption = gallery.querySelector('.plate-caption');
  const motion = window.matchMedia('(prefers-reduced-motion: reduce)');
  const sky = gallery.querySelector('.skyscape');
  let current = 0, timer = 0, visible = true, hover = false;
  let playing = !motion.matches;
  const queue = () => {
    clearTimeout(timer);
    if (playing && visible && !document.hidden && !hover) {
      timer = setTimeout(() => show(1), 9000);
    }
  };
  function show(step) {
    const next = (current + step + slides.length) % slides.length;
    slides[current].setAttribute('aria-hidden', 'true');
    notes[current].hidden = true;
    current = next;
    slides[current].setAttribute('aria-hidden', 'false');
    notes[current].hidden = false;
    queue();
  }
  function setPlay(value) {
    playing = value;
    switcher.classList.toggle('paused', !playing);
    const label = playing ? 'Pause gallery' : 'Play gallery';
    switcher.setAttribute('aria-label', label);
    switcher.title = label;
    caption.setAttribute('aria-live', playing ? 'off' : 'polite');
    queue();
  }
  controls.hidden = false;
  setPlay(playing);
  controls.addEventListener('click', e => {
    const btn = e.target.closest('button');
    if (!btn) return;
    if (btn === switcher) { hover = false; setPlay(!playing); }
    else { setPlay(false); show(Number(btn.dataset.move)); }
  });
  strip.addEventListener('focusin', e => {
    if (e.target !== switcher || e.target.matches(':focus-visible')) setPlay(false);
  });
  strip.addEventListener('keydown', e => {
    if (!['ArrowLeft','ArrowRight'].includes(e.key)) return;
    e.preventDefault();
    setPlay(false);
    show(e.key === 'ArrowLeft' ? -1 : 1);
    if (e.target.tagName === 'A') notes[current].querySelector('a').focus({preventScroll:true});
  });
  strip.addEventListener('mouseenter', () => {hover = true; queue();});
  strip.addEventListener('mouseleave', () => {hover = false; queue();});
  let touch = null;
  gallery.addEventListener('touchstart', e => {
    const p = e.touches[0];
    touch = e.touches.length === 1 && p.clientY < sky.getBoundingClientRect().bottom ? p : null;
  }, {passive:true});
  gallery.addEventListener('touchend', e => {
    if (!touch) return;
    const p = e.changedTouches[0], dx = p.clientX - touch.clientX;
    if (Math.abs(dx) > 55 && Math.abs(dx) > 1.8 * Math.abs(p.clientY - touch.clientY)) {
      setPlay(false); show(dx < 0 ? 1 : -1);
    }
    touch = null;
  }, {passive:true});
  document.addEventListener('visibilitychange', queue);
  motion.addEventListener('change', () => {if (motion.matches) setPlay(false);});
  if ('IntersectionObserver' in window) {
    new IntersectionObserver(([entry]) => {visible = entry.isIntersecting; queue();}).observe(gallery);
  }
}
setupResearchGallery();
