// The three.js of the dev shell for the scripts of the page that import it: the browser has an import map, node has not.
import { registerHooks } from 'node:module';
import { pathToFileURL } from 'node:url';

const folder = process.env.THREE_JS_DIR;
export const withoutThree = !folder && 'needs THREE_JS_DIR (dev shell)';
if (folder) {
  const url = pathToFileURL(folder + '/build/three.module.js').href;
  registerHooks({ resolve: (name, context, next) => (name === 'three' ? { url, shortCircuit: true } : next(name, context)) });
}
/** @param {string} script of the page */
export const load = async (script) => ({ THREE: await import('three'), ...await import(new URL('../../factory_io/camera/' + script, import.meta.url)) });
