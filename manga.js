/* An optical plate and two maps from Fig. 8, arXiv:2606.27432v1.
   Keep the paper pixels, including the original colour calibration. */
(() => {
  const plate = document.querySelector('#manga-plate');
  if (!window.d3) {
    plate.outerHTML='<img src="assets/paths/manga-figure-8.png" alt="Five MaNGA galaxies and their velocity maps">';
    return;
  }
  const galaxies = d3.select(plate).selectAll('[data-plate]');
  const panels = d3.select(plate).selectAll('.map-panels figure:not(.velocity-key) svg');
  const windows = [[12,904],[928,980],[1908,882]];
  const magnify = document.querySelector('#enlarge');
  const guide = [
    'In VV 705, look for the red patch near the bottom of the MaNGA map. Find it again in the map made from stacked spectra.',
    'Follow the change from blue to red across UGC 3907. Several patches disappear in the stacked map.',
    'Look at the blue region in the centre of UGC 8730. The stacked map shows how few positions carry that signal.',
    'Follow the colour change along the disc. The stacked map retains the gradient across a narrower strip of the galaxy.',
    'Trace the diagonal boundary between the blue and red sides. Compare how much of each side appears in the stacked map.'
  ];
  let current = 0;
  function draw() {
    const zoom = +magnify.value;
    panels.attr('viewBox',(_,j)=>{
      const [y,h] = windows[j];
      return [13+977*current+473*(1-1/zoom),y+h/2*(1-1/zoom),946/zoom,h/zoom].join(' ');
    });
    plate.querySelector('output').value = zoom.toFixed(1)+'×';
  }
  function select(i) {
    current=i;
    galaxies.attr('aria-pressed',(_,j)=>j===current);
    const item=galaxies.nodes()[i], id=item.dataset.plate;
    d3.select('#object-name').text(item.textContent+'  ·  '+id);
    d3.select('#marvin').attr('href','https://dr17.sdss.org/marvin/galaxy/'+id+'/');
    d3.select('#look').text(guide[i]);
    const url=new URL(location.href);
    url.searchParams.set('plate',id);
    history.replaceState(null,'',url);
    draw();
  }
  galaxies.on('click',(_,i)=>select(i));
  magnify.addEventListener('input',draw);
  const initial=new URLSearchParams(location.search).get('plate');
  select(Math.max(0,galaxies.nodes().findIndex(b=>b.dataset.plate===initial)));
  plate.hidden=false;
})();
