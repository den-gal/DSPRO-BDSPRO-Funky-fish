// @ts-check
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
