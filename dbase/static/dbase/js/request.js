function getCookie(name) {
  const cookie = document.cookie.split(';')
    .map(text => text.trim())
    .find(text => text.startsWith(`${name}=`));
  return cookie && decodeURIComponent(cookie.slice(name.length + 1));
}

/**
 * Sends a request to this website. Unlike fetch, this fails if the server returns an error.
 * @param {string} url
 * @param {string} method
 * @param {URLSearchParams} data fields for a POST request
 * @returns {Promise<Response>}
 */
export async function request(url, { method = 'GET', data } = {}) {
  const headers = {};
  if (!/^(GET|HEAD|OPTIONS|TRACE)$/i.test(method)) {
    headers['X-CSRFToken'] = getCookie('csrftoken') ?? '';
  }
  // Never send the CSRF token to other websites
  const response = await fetch(url, { method, headers, body: data, mode: 'same-origin' });
  if (!response.ok) {
    throw new Error(`${url} returned status ${response.status}`);
  }
  return response;
}

/**
 * Sends a form, or the request of a button with data-action and data-method.
 * @param {HTMLElement} trigger
 * @param {Object} changes values that replace the values of the form
 * @returns {Promise<Object|null>} the response, or null if it failed
 */
export async function submit(trigger, changes = {}) {
  const data = new URLSearchParams(
    trigger instanceof HTMLFormElement ? new FormData(trigger) : undefined
  );
  for (const [name, value] of Object.entries(changes)) {
    data.set(name, value);
  }
  try {
    const response = await request(trigger.getAttribute('action') || trigger.dataset.action, {
      method: trigger.getAttribute('method') || trigger.dataset.method,
      data,
    });
    return await response.json();
  } catch (error) {
    console.error('The request failed', error);
    return null;
  }
}
