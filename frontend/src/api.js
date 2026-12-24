const API_BASE = (import.meta.env?.VITE_API_BASE_URL || '').replace(/\/$/, '');

/** POST JSON and return the answer ('json' or 'blob'). Errors carry a message people can read. */
export async function post(path, body, { fallback, signal, as = 'json' }) {
  let message = fallback;
  try {
    const response = await fetch(API_BASE + path, {
      method: 'POST', headers: { 'Content-Type': 'application/json' }, signal, body: JSON.stringify(body),
    });
    if (response.ok) return await response[as]();
    if (response.status >= 500) message = 'The server is busy or waking up. Please wait a minute and try again.';
    const { detail } = await response.json();
    if (typeof detail === 'string') message = detail;
  } catch (error) {
    if (signal?.aborted) return new Promise(() => {}); // Reset or closed: nobody may act on this answer any more.
    if (error instanceof TypeError) message = "Can't reach the server. Check your connection and try again.";
  }
  throw new Error(message);
}

export const health = () => fetch(API_BASE + '/api/health').then(r => r.ok ? r.json() : Promise.reject());

export function saveFile(blob, name) {
  const url = URL.createObjectURL(blob);
  const link = document.createElement('a');
  link.href = url;
  link.download = name;
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 1500);
}
