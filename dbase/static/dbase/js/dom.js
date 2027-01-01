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

/**
 * Hides the tooltips in the container. Call this before moving the container in the DOM:
 * the browser may not report that the mouse or the focus left, so they would stay open.
 */
export function hideTooltips(container) {
  for (const elem of container.querySelectorAll('[data-bs-toggle="tooltip"]')) {
    Tooltip.getInstance(elem)?.hide();
  }
}
