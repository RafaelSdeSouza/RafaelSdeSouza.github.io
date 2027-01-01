// Check the latest typeset edition on the canonical domain only.
(() => {
  const $ = id => document.getElementById('cv-' + id);
  const root = document.querySelector('.cv-layout');
  const project = '/CV_rafael_academic/';
  const index = $('sections');
  const picture = $('sheet').querySelector('img');
  const remote = location.origin === 'https://rafaelsdesouza.com.br';
  let dir = 'assets/cv/', version = '', pages = Number(root.dataset.pages);
  let current = 1, selected, interacted = false;
  const file = name => dir + name + version;
  function show(page, active) {
    current = Math.max(1, Math.min(pages, page));
    const links = Array.from(index.querySelectorAll('a'));
    selected = active || links.filter(a => Number(a.dataset.sheet) <= current).at(-1);
    for (const a of links) {
      if (a === selected) a.setAttribute('aria-current', 'location');
      else a.removeAttribute('aria-current');
    }
    $('prev').disabled = current === 1;
    $('next').disabled = current === pages;
    $('page').textContent = 'Page ' + current + ' of ' + pages;
    $('sheet').href = file('cv.pdf') + '#page=' + current;
    picture.alt = 'Open page ' + current + ' of the full academic CV in PDF';
    picture.src = file('page-' + current + '.png');
  }
  $('controls').hidden = false;
  const requested = () => Number(/^#page=(\d+)$/.exec(location.hash)?.[1]) || 1;
  function navigate(n, item) {
    interacted = true;
    show(n, item);
    history.replaceState(null, '', '#page=' + current);
    if (item && window.matchMedia('(max-width: 780px)').matches) $('view').scrollIntoView({block:'start'});
  }
  show(requested());
  index.addEventListener('click', event => {
    const item = event.target.closest('[data-sheet]');
    if (!item || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey || event.button) return;
    event.preventDefault();
    navigate(Number(item.dataset.sheet), item);
  });
  $('prev').onclick = () => navigate(current - 1);
  $('next').onclick = () => navigate(current + 1);
  $('view').addEventListener('keydown', event => {
    if (event.altKey || event.ctrlKey || event.metaKey) return;
    if (event.key === 'ArrowLeft' || event.key === 'ArrowRight') {
      event.preventDefault();
      navigate(current + (event.key === 'ArrowRight' ? 1 : -1));
    }
  });
  window.addEventListener('hashchange', () => show(requested()));
  picture.addEventListener('error', () => {
    picture.hidden = true;
    if (!$('sheet').querySelector('span')) {
      const more = document.createElement('span');
      more.textContent = 'Read this page in the PDF';
      $('sheet').append(more);
    }
  });
  picture.addEventListener('load', () => {
    picture.hidden = false;
    $('sheet').querySelector('span')?.remove();
  });
  async function sync() {
    const options = {cache:'no-cache', credentials:'omit', redirect:'error', signal:AbortSignal.timeout(8000)};
    const manifest = await fetch(project + 'cv.json', options);
    if (!manifest.ok) return;
    const m = await manifest.json();
    if (m.schema !== 1 || !Number.isInteger(m.pages) || m.pages < 5 || m.pages > 80 ||
        !/^[a-f0-9]{64}$/.test(m.sha256) || !/^[A-Za-z]+ 20\d\d$/.test(m.edition) ||
        !Array.isArray(m.sections) || !m.sections.length ||
        !m.sections.every(s => typeof s.label === 'string' && Number.isInteger(s.page) && s.page > 0 && s.page <= m.pages)) return;
    const rev = '?v=' + m.sha256.slice(0,16);
    const pdf = await fetch(project + 'cv.pdf' + rev, options);
    if (!pdf.ok) return;
    const bytes = await pdf.arrayBuffer();
    if (new TextDecoder().decode(bytes.slice(0,5)) !== '%PDF-') return;
    const digest = await crypto.subtle.digest('SHA-256',bytes);
    const hash = Array.from(new Uint8Array(digest), n => n.toString(16).padStart(2,'0')).join('');
    if (hash !== m.sha256 || interacted) return;
    dir = project;
    version = rev;
    pages = m.pages;
    $('open').href = $('save').href = file('cv.pdf');
    $('edition').textContent = m.edition + ' · ' + pages + ' pages';
    index.replaceChildren(...m.sections.map(section => {
      const a = document.createElement('a'), span = document.createElement('span');
      a.href = file('cv.pdf') + '#page=' + section.page;
      a.dataset.sheet = String(section.page);
      a.textContent = section.label;
      span.textContent = String(section.page).padStart(2,'0');
      a.append(span);
      return a;
    }));
    show(requested());
  }
  if (remote) sync().catch(() => { /* Keep the verified local PDF and its page index together. */ });
})();
