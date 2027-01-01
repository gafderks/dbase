import { Tooltip } from 'bootstrap';

export function createElement(tag, className, ...children) {
  const elem = document.createElement(tag);
  elem.className = className;
  elem.append(...children);
  return elem;
}

/**
 * Creates the element that is described by the HTML.
 */
export function parseElement(html) {
  const template = document.createElement('template');
  template.innerHTML = html;
  return template.content.firstElementChild;
}

export function initTooltips(container) {
  for (const elem of container.querySelectorAll('[data-bs-toggle="tooltip"]')) {
    Tooltip.getOrCreateInstance(elem);
  }
}
