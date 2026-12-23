// node pictures.mjs URL OUT_DIR VIEWS.json : pictures of a running factory page (factory_io/camera/viewer.py), drawn by the real
// graphics card, each through the camera that VIEWS.json gives. pictures.py makes that file, calls this, and adds the lens.
// Writes NAME_straight.png and NAME_outline.png (white where the model is), wider than the photo by its margin.
import fs from 'node:fs';
import path from 'node:path';
import { chromium } from 'playwright-core';

const [url, outDir, viewsFile] = process.argv.slice(2);
const views = JSON.parse(fs.readFileSync(viewsFile, 'utf8'));
fs.mkdirSync(outDir, { recursive: true });
const browser = await chromium.launch({
  executablePath: process.env.CHROME ?? '/usr/bin/google-chrome', headless: true,
  args: ['--use-angle=gl-egl', '--ignore-gpu-blocklist', '--enable-gpu', '--force-device-scale-factor=1', '--hide-scrollbars'],
});
const page = await browser.newPage({ viewport: { width: 1280, height: 960 }, deviceScaleFactor: 1 });
page.on('pageerror', (error) => console.log('page error:', error.message));
// The page gives no handle on its scene. This adds one on the way, so the files of a candidate stay as they are.
await page.route('**/page/main.js', async (route) => {
  const response = await route.fetch();
  const handle = '\n;window.__factory = { stage, THREE, get motion() { return motion; }, get hoses() { return hoses; }, get rack() { return rack; } };';
  await route.fulfill({ response, body: (await response.text()) + handle });
});
await page.goto(`${url}/factory?play=0&lens=0`);
await page.waitForFunction(() => document.body.dataset.loaded === 'true', null, { timeout: 60000 });
const renderer = await page.evaluate(() => {
  const gl = window.__factory.stage.renderer.getContext();
  return gl.getParameter(gl.getExtension('WEBGL_debug_renderer_info').UNMASKED_RENDERER_WEBGL);
});
if (/swiftshader|llvmpipe|software/i.test(renderer)) throw new Error('no graphics card: ' + renderer);

for (const [name, view] of Object.entries(views)) {
  const { picture, outline } = await page.evaluate(async (view) => {
    const { stage, motion, hoses, rack, THREE } = window.__factory;
    const { drawn: [w, h], margin } = view;
    stage.renderer.setAnimationLoop(null);
    document.body.classList.add('bare');
    // The same pucks as in the photo, whatever the view before this one had. A place with null is empty there.
    rack?.paint(view.pucks ?? Object.fromEntries([...rack.places].map(([slot, { first }]) => [slot, first])));
    for (const [slot, { meshes }] of rack?.places ?? []) for (const mesh of meshes) mesh.visible = view.pucks?.[slot] !== null;
    // And no joint stays where the view before this one had it.
    const rest = [...motion.joints.byName.values()].filter(({ follows }) => !follows).map((joint) => [joint.name, joint.rest]);
    const idle = Object.values(motion.file.poses ?? {}).map((station) => station.idle ?? {});
    for (const [joint, value] of Object.entries(Object.assign(Object.fromEntries(rest), ...idle, view.joints))) motion.joints.setJoint(joint, value);
    stage.loaded.updateMatrixWorld(true);
    hoses?.update();
    if (stage.overlay) stage.overlay.visible = false;
    stage.renderer.setPixelRatio(1);
    stage.renderer.setSize(w, h, false);
    if (stage.composer) {
      stage.composer.setPixelRatio(1);
      stage.composer.setSize(w, h);
    } else stage.picture.resize(w, h);
    const { eye } = stage;
    const across = (/** @type {number[]} */ v) => new THREE.Vector3(...v);
    eye.quaternion.setFromRotationMatrix(new THREE.Matrix4().makeBasis(across(view.right), across(view.up), across(view.back)));
    eye.position.set(...view.eye);
    eye.fov = 2 * THREE.MathUtils.radToDeg(Math.atan(view.H * margin / 2 / view.fx));
    eye.aspect = w / h;
    eye.near = 0.02;
    eye.clearViewOffset();
    // The optical axis need not be in the middle of the photo.
    eye.setViewOffset(w, h, -(view.cx + 0.5 - view.W / 2) / view.W / margin * w, -(view.cy + 0.5 - view.H / 2) / view.H / margin * h, w, h);
    eye.updateProjectionMatrix();
    eye.updateMatrixWorld(true);
    // Older pages have neither: their lamp always burns, and all their pictures look like photos of the phone.
    stage.setOnline?.(view.online);
    if (stage.picture) stage.picture.station = view.station;
    // The joints have moved, and the shadows must follow: the older pages have a map of them, the newer ones ask for it when told so.
    stage.renderer.shadowMap.needsUpdate = true;
    stage.invalidate();
    // As bright as the frame, as the page does it in its view through that camera (frame_exposure.js). Older pages cannot.
    const matching = view.frame && stage.picture && 'exposure' in stage.picture ? await import('/page/frame_exposure.js') : null;
    if (stage.picture) stage.picture.exposure = 1;
    if (matching) {
      const frame = new Image();
      frame.src = view.frame;
      await frame.decode();
      stage.draw();
      const edge = (1 - 1 / margin) / 2;
      const own = matching.sampleOf(stage.renderer.domElement, [edge * w, edge * h, w / margin, h / margin]);
      stage.picture.exposure = matching.exposureFrom(matching.sampleOf(frame), own) ?? 1;
    }
    // The page adds up drawings while it stands still. Pages from before 2026-12-23 draw once.
    if (stage.picture) for (let i = 0; i <= 64; i++) stage.draw(undefined, i > 0); else stage.draw(true);
    const picture = stage.renderer.domElement.toDataURL('image/png');
    const { scene, renderer } = stage;
    const { background } = scene;
    scene.background = new THREE.Color(0);
    scene.overrideMaterial = new THREE.MeshBasicMaterial({ color: 0xffffff, side: THREE.DoubleSide, toneMapped: false });
    const others = scene.children.filter((node) => node !== stage.loaded && node.visible);
    for (const node of others) node.visible = false;
    renderer.setRenderTarget(null);
    renderer.render(scene, eye);
    const outline = renderer.domElement.toDataURL('image/png');
    for (const node of others) node.visible = true;
    scene.overrideMaterial = null;
    scene.background = background;
    return { picture, outline };
  }, view);
  for (const [what, data] of Object.entries({ straight: picture, outline })) fs.writeFileSync(path.join(outDir, `${name}_${what}.png`), Buffer.from(data.split(',')[1], 'base64'));
}
await browser.close();
