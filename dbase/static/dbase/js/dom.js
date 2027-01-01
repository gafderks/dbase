export function createElement(tag, className, ...children) {
  const elem = document.createElement(tag);
  elem.className = className;
  elem.append(...children);
  return elem;
}
