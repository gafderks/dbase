import $ from 'jquery';
import { Tooltip } from 'bootstrap';
import { request } from 'dbase/request';

const catalogModal = document.getElementById('catalogModal');

catalogModal.addEventListener('show.bs.modal', async function(event) {
  // try to retrieve catalogUrl from relatedTarget attribute, for Autocomplete initiator
  let catalogUrl = event.relatedTarget.catalogUrl;
  if (catalogUrl === undefined) {
    // retrieve catalog from DOM data attribute
    catalogUrl = $(event.relatedTarget).data('catalog-item');
  }
  const $modal = $(catalogModal);
  try {
    const response = await request(catalogUrl);
    $modal.find('.modal-body').html(await response.text());
    $modal.find('.modal-body [data-bs-toggle="tooltip"]').each((i, elem) => {
      Tooltip.getOrCreateInstance(elem);
    });
  } catch (error) {
    console.error('The material could not be loaded', error);
  }
});

catalogModal.addEventListener('hidden.bs.modal', function() {
  // remove the material card from the modal and show the loading spinner again
  const $modal = $(catalogModal);
  $modal.find('.modal-body').html(`<div class="d-flex justify-content-center">
      <div class="spinner-grow text-secondary m-5" role="status">
        <span class="visually-hidden">${$modal.data('loading')}</span>
      </div>
    </div>`);
});
