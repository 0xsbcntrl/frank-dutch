import { ui } from './ui-language.mjs';

const dialog = document.querySelector('#reference-dialog');

if (dialog) {
  const title = dialog.querySelector('#reference-title');
  const publisher = dialog.querySelector('#reference-publisher');
  const note = dialog.querySelector('#reference-note');
  const source = dialog.querySelector('#reference-source');
  const preview = dialog.querySelector('#reference-preview');
  const frame = dialog.querySelector('#reference-frame');
  const embedPublisher = dialog.querySelector('#reference-embed-publisher');
  const embedNote = dialog.querySelector('#reference-embed-note');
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
      const embed = link.dataset.referenceEmbed;
      preview.hidden = !embed;
      dialog.classList.toggle('has-frame', Boolean(embed));
      embedNote.textContent = link.dataset.embedNote ?? '';
      embedNote.hidden = !embedNote.textContent;
      if (embed) {
        embedPublisher.textContent = link.dataset.embedPublisher + ' · ' + ui.embeddedSource;
        frame.title = link.dataset.embedPublisher + ' — ' + link.dataset.reference;
        // The Archive's BookReader fetches its data with CORS; an opaque origin is rejected.
        const url = new URL(embed, document.baseURI);
        const archiveReader = url.origin === 'https://archive.org' && url.pathname.startsWith('/embed/');
        frame.sandbox.toggle('allow-same-origin', archiveReader && url.origin !== location.origin);
        frame.src = embed;
      }
      dialog.showModal();
    });
  }

  dialog.addEventListener('click', event => {
    if (event.target !== dialog) return;
    const bounds = dialog.getBoundingClientRect();
    if (event.clientX < bounds.left || event.clientX > bounds.right ||
        event.clientY < bounds.top || event.clientY > bounds.bottom) dialog.close();
  });
  dialog.addEventListener('close', () => {
    frame.removeAttribute('src');
    frame.sandbox.remove('allow-same-origin');
    opener?.focus();
  });
}
