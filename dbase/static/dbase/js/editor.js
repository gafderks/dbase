/**
 * Rich text editor for textareas that are rendered by booking.widgets.RichTextWidget.
 */
import tinymce from 'tinymce';
import 'tinymce/icons/default';
import 'tinymce/models/dom';
import 'tinymce/themes/silver';
import 'tinymce/skins/ui/oxide/skin.js';
import 'tinymce/skins/ui/oxide/content.js';
import 'tinymce/skins/content/default/content.js';
import 'tinymce/plugins/code';
import 'tinymce/plugins/image';
import 'tinymce/plugins/link';
import 'tinymce/plugins/lists';
import 'tinymce/plugins/media';
import 'tinymce-i18n/langs8/nl.js';

document.addEventListener('DOMContentLoaded', () => {
  for (const target of document.querySelectorAll('textarea.rich-text-editor')) {
    tinymce.init({
      target,
      license_key: 'gpl',
      language: target.dataset.language === 'nl' ? 'nl' : undefined,
      plugins: 'code image link lists media',
      toolbar: 'bold italic underline removeformat | numlist bullist | '
        + 'image media hr | link unlink | undo redo | code',
      menubar: false,
      promotion: false,
      branding: false,
      width: '100%',
      height: 350,
      convert_urls: false, // keep URLs exactly as they are stored
      entity_encoding: 'raw',
      paste_data_images: false, // images belong in the material images
    });
  }
});
