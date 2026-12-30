/**
 * Highlights the current day in the bar at the top, and the current part of day and game
 * or list in the menu next to the days.
 *
 * The scroll spy of Bootstrap 5 is not suitable. It supports only one menu, and removes
 * the highlight when the heading that a link refers to is not on the screen anymore.
 */

// A section is current once its top is this close to the top of the window. This is
// more than the scroll margin of the sections, so that following a link highlights it.
const OFFSET = 100;

function getTarget(link) {
  return document.getElementById(decodeURIComponent(link.hash.slice(1)));
}

/**
 * Returns the last link of which the target has been reached.
 */
function findCurrent(links) {
  let current;
  for (const link of links) {
    const target = getTarget(link);
    if (target && target.getBoundingClientRect().top <= OFFSET) {
      current = link;
    }
  }
  return current;
}

function isAtBottom() {
  const { scrollHeight, clientHeight } = document.documentElement;
  return window.scrollY > 0 && window.scrollY + clientHeight >= scrollHeight - 1;
}

function update() {
  const dayLinks = [...document.querySelectorAll('#scroll_pills .nav-link')];
  const menuLinks = [...document.querySelectorAll('.day-nav .nav-link')];
  // The last sections may be too short to reach the top of the window
  const atBottom = isAtBottom();
  const day = atBottom ? dayLinks.at(-1) : findCurrent(dayLinks) || dayLinks[0];
  const item = atBottom ? menuLinks.at(-1) : findCurrent(menuLinks);
  // Games and lists are in a menu below the link of their part of day
  const partOfDay = item?.parentElement.previousElementSibling;

  for (const link of [...dayLinks, ...menuLinks]) {
    link.classList.toggle('active', [day, item, partOfDay].includes(link));
  }
}

let isScheduled = false;

/**
 * Updates the highlighted links before the next repaint.
 */
export function updateScrollSpy() {
  if (!isScheduled) {
    isScheduled = true;
    window.requestAnimationFrame(() => {
      isScheduled = false;
      update();
    });
  }
}

export function initScrollSpy() {
  window.addEventListener('scroll', updateScrollSpy, { passive: true });
  window.addEventListener('resize', updateScrollSpy);
  updateScrollSpy();
}
