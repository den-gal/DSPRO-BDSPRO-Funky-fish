// @ts-check
/** A number of the address; null if it is not there or is none. @param {URLSearchParams} query @param {string} name */
export function numberIn(query, name) {
  const text = query.get(name)?.trim();
  return text && Number.isFinite(Number(text)) ? Number(text) : null;
}

/** The element of the page with this id, of the kind the caller expects; a page without it is broken.
 * @template {HTMLElement} T
 * @param {string} id
 * @param {{ new(): T, prototype: T }} kind
 * @returns {T}
 */
export function element(id, kind) {
  const found = document.getElementById(id);
  if (!(found instanceof kind)) throw new Error(`the page has no ${kind.name} #${id}`);
  return found;
}
