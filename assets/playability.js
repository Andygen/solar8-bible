(() => {
  const page = document.querySelector('.playability');
  const world = page.querySelector('#planet');
  const retry = page.querySelector('#retry');
  const shown = page.querySelector('#shown');
  const results = page.querySelector('.records');
  const rows = [...results.querySelectorAll('tbody tr')];
  function filter() {
    let count = 0;
    for (const row of rows) {
      row.hidden = (world.value && world.value !== row.dataset.world) ||
        (retry.checked && row.dataset.retry !== '1');
      if (!row.hidden) count++;
    }
    shown.value = count + ' / ' + rows.length;
    page.querySelector('#empty').hidden = count !== 0;
    results.hidden = count === 0;
    results.scrollTop = 0;
  }
  world.addEventListener('change', filter);
  retry.addEventListener('change', filter);
  page.querySelector('#filters').hidden = false;
  filter();

  // Shared dialog controls and keyboard behaviour are provided by solar.js.
  const viewer = page.querySelector('#image-dialog');
  for (const link of page.querySelectorAll('.captures a')) {
    link.addEventListener('click', event => {
      if (event.ctrlKey || event.metaKey || event.shiftKey || !viewer?.showModal) return;
      event.preventDefault();
      const image = viewer.querySelector('img');
      image.src = link.href;
      image.alt = link.querySelector('img').alt;
      viewer.querySelector('p').textContent = image.alt;
      viewer.showModal();
    });
  }
})();
