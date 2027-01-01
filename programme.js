/* Keep the two coordinate plots and the corresponding explorer URL in sync. */
(() => {
  const sky = document.querySelector('#gds4608');
  const options = sky.querySelector('.radius-switch');
  const layer = sky.querySelector('.contour-toggle');
  const jump = sky.querySelector('[data-pixel-link]');
  const field = sky.querySelector('.sky-grid');
  for (const button of options.querySelectorAll('button')) {
    button.addEventListener('click', () => {
      const mode = button.dataset.radius;
      for (const item of sky.querySelectorAll('[data-coordinate]')) {
        item.hidden = item.dataset.coordinate !== mode;
      }
      for (const choice of options.querySelectorAll('button')) {
        choice.setAttribute('aria-pressed', String(choice === button));
      }
      const dest = new URL(jump.href);
      dest.searchParams.set('rho', mode);
      jump.href = dest.href;
    });
  }
  layer.addEventListener('click', () => {
    const raw = field.classList.toggle('sky-raw');
    layer.setAttribute('aria-pressed', String(!raw));
    sky.querySelector('[data-note]').style.visibility = raw ? 'hidden' : 'visible';
  });
  options.hidden = layer.hidden = false;

  // Snap to Table 4 rather than interpolating rates at unreported temperatures.
  const ratePlate = document.querySelector('.rates');
  const input = ratePlate.querySelector('input');
  const marks = Array.from(ratePlate.querySelectorAll('[data-temp]'));
  const [rate, factor] = ratePlate.querySelectorAll('strong');
  function selectRate(i) {
    const dot = marks[i];
    const t = dot.dataset.temp + ' GK';
    for (const point of marks) point.classList.toggle('chosen',point === dot);
    ratePlate.querySelector('.rates-guide').setAttribute('transform','translate('+dot.getAttribute('cx')+' 0)');
    ratePlate.querySelector('output').textContent = t;
    input.value = i;
    input.setAttribute('aria-valuetext',t + ', median rate ' + dot.dataset.rate + ', uncertainty factor ' + dot.dataset.factor);
    rate.textContent = dot.dataset.rate;
    factor.textContent = dot.dataset.factor;
  }
  input.addEventListener('input',() => selectRate(input.valueAsNumber));
  const plot = ratePlate.querySelector('svg');
  plot.addEventListener('click',event => {
    const x = new DOMPoint(event.clientX,event.clientY).matrixTransform(plot.getScreenCTM().inverse()).x;
    const distances = marks.map(d => Math.abs(x - Number(d.getAttribute('cx'))));
    selectRate(distances.indexOf(Math.min(...distances)));
  });
  selectRate(input.valueAsNumber);
  input.closest('.rates-controls').hidden = false;


  const viewer = document.querySelector('#paper-viewer');
  if (!viewer.showModal) return;
  const stage = viewer.querySelector('div');
  for (const link of document.querySelectorAll('.plate-link')) {
    link.setAttribute('aria-haspopup','dialog');
    link.addEventListener('click',event => {
      if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey || event.button) return;
      event.preventDefault();
      const figure = link.closest('figure').cloneNode(true);
      const img = figure.querySelector('img');
      img.loading = 'eager';
      figure.querySelector('.plate-link').replaceWith(img);
      stage.replaceChildren(figure);
      viewer.querySelector('form a').href = link.href;
      viewer.showModal();
      viewer.scrollTop = 0;
      viewer.querySelector('button').focus();
    });
  }
  viewer.addEventListener('click',e => {
    if (e.target !== viewer) return;
    const r = viewer.getBoundingClientRect();
    if (e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom) viewer.close();
  });
})();
