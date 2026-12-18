import * as THREE from 'three';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';
import { RoomEnvironment } from 'three/examples/jsm/environments/RoomEnvironment.js';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { Animator, actionsFor, type Action } from './engine/animate';
import { poseAll } from './engine/motion';
import { tagXray, xrayMaterial } from './engine/xray';
import type { Manifest } from './engine/types';
import './style.css';

interface Part { name: string; component: string; item: string; dims_in: [number, number, number] | null }
interface Entry { file: string; manifest: string; model: string; category: string; title: string; part_number: string; parts: Part[] }

const CATEGORY_ORDER = ['Butt hinges', 'Continuous hinges', 'Locks', 'Levers', 'Exit devices', 'Closers', 'Protection plates'];
const $ = <T extends HTMLElement>(id: string) => document.getElementById(id) as T;
const esc = (s: string) => s.replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);

// ---- 3D view: orbit with the mouse (left drag turn, right drag move, wheel zoom) ----
const viewEl = $('view');
const renderer = new THREE.WebGLRenderer({ antialias: true });
renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
renderer.toneMapping = THREE.ACESFilmicToneMapping;
viewEl.appendChild(renderer.domElement);
const scene = new THREE.Scene();
scene.background = new THREE.Color(0xeef1f4);
scene.environment = new THREE.PMREMGenerator(renderer).fromScene(new RoomEnvironment(), 0.04).texture;
const sun = new THREE.DirectionalLight(0xffffff, 1.4);
sun.position.set(3, 6, 4);
scene.add(sun, new THREE.HemisphereLight(0xffffff, 0x888877, 0.6));
const camera = new THREE.PerspectiveCamera(40, 1, 0.0005, 100);
camera.position.set(0.3, 0.25, 0.35);
const controls = new OrbitControls(camera, renderer.domElement);
controls.enableDamping = true;
const content = new THREE.Group();
scene.add(content);

function resize() {
  const w = viewEl.clientWidth || 1, h = viewEl.clientHeight || 1;
  renderer.setSize(w, h);
  camera.aspect = w / h;
  camera.updateProjectionMatrix();
}
new ResizeObserver(resize).observe(viewEl);
resize();

function frame(o: THREE.Object3D) {
  const box = new THREE.Box3().setFromObject(o);
  if (box.isEmpty()) return;
  const c = box.getCenter(new THREE.Vector3()), r = box.getSize(new THREE.Vector3()).length() / 2;
  controls.target.copy(c);
  camera.position.copy(c).addScaledVector(new THREE.Vector3(1, 0.8, 1.2).normalize(), Math.max(r * 2.6, 0.05));
  camera.near = Math.max(r / 200, 0.0002);
  camera.far = r * 100 + 1;
  camera.updateProjectionMatrix();
}

const loader = new GLTFLoader();
let loadToken = 0;
function message(text: string) {
  viewEl.querySelector('.msg')?.remove();
  if (!text) return;
  const d = document.createElement('div');
  d.className = 'msg';
  d.textContent = text;
  viewEl.appendChild(d);
}

// ---- Animate (plays the motions the model already defines) and X-ray (covers see-through) ----
const animBtn = $<HTMLButtonElement>('animate'), xrayBtn = $<HTMLButtonElement>('xray');
let animator: Animator | null = null;
let xrayOn = false;
let model: THREE.Object3D | null = null;

function resetModel() {
  animator = null; model = null; xrayOn = false;
  animBtn.disabled = xrayBtn.disabled = true;
  animBtn.classList.remove('on'); xrayBtn.classList.remove('on');
  animBtn.title = xrayBtn.title = '';
}
function setupModel(scene: THREE.Object3D, man: Manifest) {
  model = scene;
  scene.traverse((o) => {
    const ud = o.userData;
    if (ud.obm_component) ud.component = ud.obm_component;
    ud.basePos = o.position.clone();
    ud.baseQuat = o.quaternion.clone();
  });
  tagXray(scene, man.family);
  let tagged = false;
  scene.traverse((o) => { if (o.userData.xray) tagged = true; });
  xrayBtn.disabled = !tagged;
  xrayBtn.title = tagged ? 'See through the covers to the parts inside' : 'This model has nothing hidden inside to show';
  const actions: Action[] = actionsFor(man);
  if (actions.length) {
    animator = new Animator(actions, (values) => poseAll(scene, man, values));
    animBtn.disabled = false;
    animBtn.title = actions.map((a) => a.open).join(', ');
  } else animBtn.title = 'This model has no motion data';
}
function applyXray() {
  model?.traverse((o) => {
    const m = o as THREE.Mesh;
    if (!m.isMesh || !o.userData.xray) return;
    if (xrayOn) {
      o.userData.origMat ??= m.material;
      const orig = o.userData.origMat as THREE.Material | THREE.Material[];
      m.material = Array.isArray(orig) ? orig.map((x) => xrayMaterial(x, o.userData.xray)) : xrayMaterial(orig, o.userData.xray);
    } else if (o.userData.origMat) m.material = o.userData.origMat;
  });
}
animBtn.addEventListener('click', () => {
  if (!animator) return;
  const on = !animator.loop;
  if (on) animator.setLoop(true); else animator.stop();
  animBtn.classList.toggle('on', on);
  animBtn.textContent = on ? 'Stop' : 'Animate';
});
xrayBtn.addEventListener('click', () => { xrayOn = !xrayOn; xrayBtn.classList.toggle('on', xrayOn); applyXray(); });
let last = performance.now();
renderer.setAnimationLoop(() => {
  const now = performance.now();
  animator?.step(Math.min((now - last) / 1000, 0.1));
  last = now;
  controls.update();
  renderer.render(scene, camera);
});

// ---- Parts tab: every part of the model with its overall size ----
const fmt = (v: number) => v.toFixed(3);
function showParts(e: Entry) {
  const parts = [...e.parts].sort((a, b) => a.name.localeCompare(b.name, undefined, { numeric: true }));
  const rows = parts.map((p) => {
    const d = p.dims_in ? p.dims_in.map((v) => `<td class="n">${fmt(v)}</td>`).join('') : '<td class="n">-</td>'.repeat(3);
    return `<tr><td>${esc(p.name)}</td><td class="c">${esc(p.component)}</td><td>${esc(String(p.item))}</td>${d}</tr>`;
  }).join('');
  $('parts').innerHTML =
    `<p class="note">${parts.length} parts. Sizes are inches: the overall size of each part along the model's X, Y and Z (Z is up).</p>` +
    `<table><thead><tr><th>Part</th><th>Component</th><th>Item</th><th>X</th><th>Y</th><th>Z</th></tr></thead><tbody>${rows}</tbody></table>`;
}

async function select(e: Entry, button: HTMLElement) {
  document.querySelectorAll('.item.on').forEach((b) => b.classList.remove('on'));
  button.classList.add('on');
  $('title').innerHTML = `${esc(e.title)}<small>${esc(e.part_number)}</small>`;
  showParts(e);
  const token = ++loadToken;
  resetModel();
  content.clear();
  message('Loading...');
  try {
    const [gltf, man] = await Promise.all([loader.loadAsync(e.file), fetch(e.manifest).then((r) => r.json() as Promise<Manifest>)]);
    if (token !== loadToken) return;
    content.add(gltf.scene);
    frame(gltf.scene);
    message('');
    setupModel(gltf.scene, man);
  } catch (err) {
    if (token === loadToken) message(`This model did not load: ${err instanceof Error ? err.message : err}`);
  }
}

// ---- Tabs ----
document.querySelectorAll<HTMLButtonElement>('nav button').forEach((b) =>
  b.addEventListener('click', () => {
    document.querySelectorAll('nav button').forEach((x) => x.classList.toggle('on', x === b));
    $('view').hidden = b.dataset.tab !== 'view';
    $('parts').hidden = b.dataset.tab !== 'parts';
    if (b.dataset.tab === 'view') resize();
  }),
);

// ---- Sidebar: models grouped by category ----
async function start() {
  const catalog: Entry[] = await (await fetch('catalog.json')).json();
  const groups = new Map<string, Entry[]>();
  for (const e of catalog) groups.set(e.category, [...(groups.get(e.category) ?? []), e]);
  const cats = [...groups.keys()].sort((a, b) => (CATEGORY_ORDER.indexOf(a) + 99) % 99 - (CATEGORY_ORDER.indexOf(b) + 99) % 99);
  const list = $('list');
  let first: [Entry, HTMLElement] | null = null;
  for (const cat of cats) {
    const items = groups.get(cat)!.sort((a, b) => a.title.localeCompare(b.title, undefined, { numeric: true }));
    const det = document.createElement('details');
    det.open = true;
    det.innerHTML = `<summary>${esc(cat)} <span>(${items.length})</span></summary>`;
    for (const e of items) {
      const b = document.createElement('button');
      b.className = 'item';
      b.textContent = e.title;
      b.title = e.part_number;
      b.addEventListener('click', () => select(e, b));
      det.appendChild(b);
      first ??= [e, b];
    }
    list.appendChild(det);
  }
  if (first) select(...first);
  else message('No models found.');
}
start();
