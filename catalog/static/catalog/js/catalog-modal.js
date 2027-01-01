import { initTooltips } from 'dbase/dom';
import { request } from 'dbase/request';

const catalogModal = document.getElementById('catalogModal');
const body = catalogModal.querySelector('.modal-body');
// The loading spinner
const initialContent = body.innerHTML;

catalogModal.addEventListener('show.bs.modal', async event => {
  // An Autocomplete passes the material, other initiators are elements with an attribute
  const catalogUrl = event.relatedTarget.catalogUrl ?? event.relatedTarget.dataset.catalogItem;
  try {
    const response = await request(catalogUrl);
    body.innerHTML = await response.text();
    initTooltips(body);
  } catch (error) {
    console.error('The material could not be loaded', error);
  }
});

catalogModal.addEventListener('hidden.bs.modal', () => {
  // remove the material card from the modal and show the loading spinner again
  body.innerHTML = initialContent;
});
