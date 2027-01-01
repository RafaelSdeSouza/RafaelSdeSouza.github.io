(() => {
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
})();
