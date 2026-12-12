const dialog = document.querySelector('#reference-dialog');

if (dialog) {
  const title = dialog.querySelector('#reference-title');
  const publisher = dialog.querySelector('#reference-publisher');
  const note = dialog.querySelector('#reference-note');
  const source = dialog.querySelector('#reference-source');
  let opener;

  for (const link of document.querySelectorAll('a[data-reference]')) {
    link.addEventListener('click', event => {
      if (event.button !== 0 || event.metaKey || event.ctrlKey || event.altKey || event.shiftKey) return;
      event.preventDefault();
      opener = link;
      title.textContent = link.dataset.reference;
      publisher.textContent = link.dataset.publisher;
      note.textContent = link.dataset.referenceNote;
      note.hidden = !note.textContent;
      source.href = link.href;
      dialog.showModal();
    });
  }

  dialog.addEventListener('click', event => {
    if (event.target !== dialog) return;
    const bounds = dialog.getBoundingClientRect();
    if (event.clientX < bounds.left || event.clientX > bounds.right ||
        event.clientY < bounds.top || event.clientY > bounds.bottom) dialog.close();
  });
  dialog.addEventListener('close', () => opener?.focus());
}
