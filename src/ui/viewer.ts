import * as THREE from 'three';
import { xrayMaterial } from '../models/xray';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';
import { RoomEnvironment } from 'three/examples/jsm/environments/RoomEnvironment.js';
import { inch, toInch, fmtIn } from '../core/units';

/**
 * Built-in 3D viewer. Mouse: left-drag orbit, right-drag pan, wheel zoom, click select, double-click operate.
 * Keyboard: WASD/QE move, arrows orbit, I isometric, F frame, X x-ray, M measure, 1-6 views, Esc clear.
 */
export class Viewer {
  renderer: THREE.WebGLRenderer;
  scene = new THREE.Scene();
  persp: THREE.PerspectiveCamera;
  ortho: THREE.OrthographicCamera;
  camera: THREE.Camera;
  controls: OrbitControls;
  content = new THREE.Group();
  overlay = new THREE.Group();
  selected: THREE.Object3D | null = null;
  xray = false;
  iso = false;
  measuring = false;
  private measurePts: THREE.Vector3[] = [];
  private keys = new Set<string>();
  private selBox = new THREE.Box3Helper(new THREE.Box3(), 0xffb000);
  onSelect: (o: THREE.Object3D | null, hit?: THREE.Intersection) => void = () => {};
  onOperate: (o: THREE.Object3D) => void = () => {};
  onMeasure: (text: string) => void = () => {};
  onPick: ((hit: THREE.Intersection) => boolean) | null = null;

  constructor(private el: HTMLElement) {
    this.renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
    this.renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
    this.renderer.shadowMap.enabled = true;
    this.renderer.toneMapping = THREE.ACESFilmicToneMapping;
    el.appendChild(this.renderer.domElement);
    const pm = new THREE.PMREMGenerator(this.renderer);
    this.scene.environment = pm.fromScene(new RoomEnvironment(), 0.04).texture;
    this.scene.background = new THREE.Color(0xeef1f4);
    this.persp = new THREE.PerspectiveCamera(40, 1, 0.005, 500);
    this.ortho = new THREE.OrthographicCamera(-1, 1, 1, -1, -100, 500);
    this.camera = this.persp;
    this.persp.position.set(2.5, 2, 3);
    this.controls = new OrbitControls(this.persp, this.renderer.domElement);
    this.controls.enableDamping = true;
    const sun = new THREE.DirectionalLight(0xffffff, 1.6);
    sun.position.set(3, 6, 4); sun.castShadow = true; sun.shadow.mapSize.set(2048, 2048);
    Object.assign(sun.shadow.camera, { left: -4, right: 4, top: 4, bottom: -4 });
    this.scene.add(sun, new THREE.HemisphereLight(0xffffff, 0x888877, 0.6));
    const floor = new THREE.Mesh(new THREE.PlaneGeometry(40, 40), new THREE.MeshStandardMaterial({ color: 0xd9dcdf, roughness: 0.95 }));
    floor.rotation.x = -Math.PI / 2; floor.receiveShadow = true; floor.name = '__floor'; floor.userData.floor = true;
    const grid = new THREE.GridHelper(inch(12 * 40), 40, 0x9aa3ab, 0xc3c9ce); grid.position.y = 0.0005; grid.name = '__grid';
    this.scene.add(floor, grid, this.content, this.overlay, this.selBox);
    this.selBox.visible = false;
    new ResizeObserver(() => this.resize()).observe(el);
    this.resize();
    this.bindInput();
    const loop = () => { this.tick(); requestAnimationFrame(loop); };
    loop();
  }

  setContent(o: THREE.Object3D | null, frame = true) {
    this.content.clear();
    this.select(null);
    if (o) {
      o.traverse((c) => { const m = c as THREE.Mesh; if (m.isMesh) { m.castShadow = true; m.receiveShadow = true; } });
      this.content.add(o);
      if (frame) this.frame(o);
    }
    this.applyXray();
  }

  resize() {
    const w = this.el.clientWidth || 1, h = this.el.clientHeight || 1;
    this.renderer.setSize(w, h);
    this.persp.aspect = w / h; this.persp.updateProjectionMatrix();
    this.updateOrtho();
  }
  private updateOrtho() {
    const w = this.el.clientWidth || 1, h = this.el.clientHeight || 1;
    const d = this.persp.position.distanceTo(this.controls.target) * 0.42;
    this.ortho.left = (-d * w) / h; this.ortho.right = (d * w) / h; this.ortho.top = d; this.ortho.bottom = -d;
    this.ortho.updateProjectionMatrix();
  }

  frame(o: THREE.Object3D = this.content) {
    const b = new THREE.Box3().setFromObject(o);
    if (b.isEmpty()) return;
    const c = b.getCenter(new THREE.Vector3()), r = b.getSize(new THREE.Vector3()).length() / 2;
    const dir = this.persp.position.clone().sub(this.controls.target).normalize();
    if (!isFinite(dir.x) || dir.length() < 0.5) dir.set(1, 0.8, 1.2).normalize();
    this.controls.target.copy(c);
    this.persp.position.copy(c).addScaledVector(dir, Math.max(r * 2.6, 0.08));
    this.persp.near = Math.max(r / 200, 0.0005);
    this.persp.updateProjectionMatrix();
  }

  view(name: 'front' | 'back' | 'left' | 'right' | 'top' | 'iso') {
    const t = this.controls.target, d = this.persp.position.distanceTo(t);
    const dirs: Record<string, THREE.Vector3> = {
      front: new THREE.Vector3(0, 0, -1), back: new THREE.Vector3(0, 0, 1), left: new THREE.Vector3(-1, 0, 0),
      right: new THREE.Vector3(1, 0, 0), top: new THREE.Vector3(0, 1, 0.0001), iso: new THREE.Vector3(1, 1, -1).normalize(),
    };
    this.persp.position.copy(t).addScaledVector(dirs[name], d);
  }

  setIso(on: boolean) {
    this.iso = on;
    if (on) { this.view('iso'); this.camera = this.ortho; } else this.camera = this.persp;
  }

  onXray?: (on: boolean) => void;
  setXray(on: boolean) { this.xray = on; this.applyXray(); this.onXray?.(on); }
  /** Re-apply after the scene content changes (a model loaded while x-ray is on). */
  refreshXray() { this.applyXray(); }
  private applyXray() {
    this.content.traverse((c) => {
      const m = c as THREE.Mesh; if (!m.isMesh) return;
      const kind = this.xrayKind(m);
      if (!m.userData.__mat) { m.userData.__mat = m.material; m.userData.__cast = m.castShadow; }
      if (this.xray && kind) {
        const base = m.userData.__mat as THREE.Material;
        const key = `__x_${kind}`;
        m.material = (m.userData[key] ??= xrayMaterial(base, kind));
        m.castShadow = false;
      } else { m.material = m.userData.__mat; m.castShadow = !!m.userData.__cast; }
    });
  }
  /** shell: Blender model covers/cases/leaves (src/models/xray.ts) and the door, frame and walls; casing: a body inside a cover. */
  private xrayKind(m: THREE.Object3D): 'shell' | 'casing' | '' {
    if (m.userData.xray) return m.userData.xray;
    return this.isShell(m) ? 'shell' : '';
  }
  private isShell(m: THREE.Object3D) {
    if (m.userData.xray === 'shell' || m.userData.xray === 'casing') return true;
    let x: THREE.Object3D | null = m;
    while (x) { if (x.userData.role === 'door' || x.userData.role === 'frame' || x.userData.partition || x.name === 'case' || x.name === 'mech_case' || x.name === 'rail') return true; x = x.parent; }
    return false;
  }

  select(o: THREE.Object3D | null, hit?: THREE.Intersection) {
    this.selected = o;
    if (o) { this.selBox.box.setFromObject(o); this.selBox.visible = true; } else this.selBox.visible = false;
    this.onSelect(o, hit);
  }

  private raycast(ev: MouseEvent) {
    const r = this.renderer.domElement.getBoundingClientRect();
    const v = new THREE.Vector2(((ev.clientX - r.left) / r.width) * 2 - 1, -((ev.clientY - r.top) / r.height) * 2 + 1);
    const rc = new THREE.Raycaster(); rc.setFromCamera(v, this.camera);
    const hits = rc.intersectObjects([this.content, this.scene.getObjectByName('__floor')!], true).filter((h) => (h.object as THREE.Mesh).isMesh && h.object.visible);
    if (this.xray) { const solid = hits.find((h) => !this.isShell(h.object)); if (solid) return solid; }
    return hits[0];
  }

  private bindInput() {
    const c = this.renderer.domElement;
    c.tabIndex = 0;
    let down = { x: 0, y: 0 };
    c.addEventListener('pointerdown', (e) => { down = { x: e.clientX, y: e.clientY }; c.focus(); });
    c.addEventListener('click', (e) => {
      if (Math.hypot(e.clientX - down.x, e.clientY - down.y) > 4) return;
      const h = this.raycast(e);
      if (this.onPick && h && this.onPick(h)) return;
      if (this.measuring && h) return this.addMeasure(h.point);
      if (!h || h.object.userData.floor) return this.select(null);
      this.select(h.object, h);
    });
    c.addEventListener('dblclick', (e) => { const h = this.raycast(e); if (h && !h.object.userData.floor) this.onOperate(h.object); });
    window.addEventListener('keydown', (e) => {
      if ((e.target as HTMLElement).closest('input,textarea,select')) return;
      this.keys.add(e.key.toLowerCase());
      const k = e.key.toLowerCase();
      if (k === 'i') this.setIso(!this.iso);
      if (k === 'f') this.frame(this.selected ?? this.content);
      if (k === 'x') this.setXray(!this.xray);
      if (k === 'm') { this.measuring = !this.measuring; this.measurePts = []; this.onMeasure(this.measuring ? 'Measure: click two points' : ''); }
      if (k === 'escape') { this.select(null); this.measuring = false; this.overlay.clear(); this.onMeasure(''); }
      const views = ['front', 'back', 'left', 'right', 'top', 'iso'] as const;
      if (k >= '1' && k <= '6') this.view(views[Number(k) - 1]);
    });
    window.addEventListener('keyup', (e) => this.keys.delete(e.key.toLowerCase()));
    window.addEventListener('blur', () => this.keys.clear());
  }

  private addMeasure(p: THREE.Vector3) {
    this.measurePts.push(p.clone());
    const dot = new THREE.Mesh(new THREE.SphereGeometry(inch(0.12)), new THREE.MeshBasicMaterial({ color: 0xff3366, depthTest: false }));
    dot.position.copy(p); dot.renderOrder = 10; this.overlay.add(dot);
    if (this.measurePts.length === 2) {
      const [a, b] = this.measurePts;
      const line = new THREE.Line(new THREE.BufferGeometry().setFromPoints([a, b]), new THREE.LineBasicMaterial({ color: 0xff3366, depthTest: false }));
      line.renderOrder = 10; this.overlay.add(line);
      const d = b.clone().sub(a);
      this.onMeasure(`Distance ${fmtIn(toInch(d.length()))}  (Δx ${fmtIn(toInch(Math.abs(d.x)))}, Δy ${fmtIn(toInch(Math.abs(d.y)))}, Δz ${fmtIn(toInch(Math.abs(d.z)))})`);
      this.measurePts = [];
    }
  }

  private last = performance.now();
  private tick() {
    const now = performance.now(), dt = Math.min((now - this.last) / 1000, 0.1); this.last = now;
    const k = this.keys;
    if (k.size) {
      const t = this.controls.target, cam = this.persp;
      const dist = cam.position.distanceTo(t);
      const speed = Math.max(dist, 0.3) * 0.9 * dt * (k.has('shift') ? 3 : 1);
      const fwd = t.clone().sub(cam.position); fwd.y = 0; fwd.normalize();
      const right = new THREE.Vector3().crossVectors(fwd, cam.up).normalize();
      const mv = new THREE.Vector3();
      if (k.has('w')) mv.add(fwd); if (k.has('s')) mv.sub(fwd);
      if (k.has('d')) mv.add(right); if (k.has('a')) mv.sub(right);
      if (k.has('e')) mv.y += 1; if (k.has('q')) mv.y -= 1;
      if (mv.lengthSq()) { mv.normalize().multiplyScalar(speed); cam.position.add(mv); t.add(mv); }
      const rot = 1.4 * dt;
      const off = cam.position.clone().sub(t);
      const sph = new THREE.Spherical().setFromVector3(off);
      if (k.has('arrowleft')) sph.theta -= rot; if (k.has('arrowright')) sph.theta += rot;
      if (k.has('arrowup')) sph.phi = Math.max(0.05, sph.phi - rot); if (k.has('arrowdown')) sph.phi = Math.min(Math.PI - 0.05, sph.phi + rot);
      if (k.has('=') || k.has('+')) sph.radius *= 1 - dt; if (k.has('-')) sph.radius *= 1 + dt;
      cam.position.copy(t).add(new THREE.Vector3().setFromSpherical(sph));
    }
    this.controls.update();
    if (this.iso) {
      this.updateOrtho();
      this.ortho.position.copy(this.persp.position); this.ortho.quaternion.copy(this.persp.quaternion);
    }
    if (this.selected) this.selBox.box.setFromObject(this.selected);
    this.renderer.render(this.scene, this.camera);
  }

  /** Scaled image plane for comparing a cut sheet against the model. width in inches. */
  addCutSheet(url: string, widthIn: number, plane: 'front' | 'side' | 'top', opacity: number) {
    const old = this.scene.getObjectByName('__cutsheet'); if (old) this.scene.remove(old);
    new THREE.TextureLoader().load(url, (tex) => {
      tex.colorSpace = THREE.SRGBColorSpace;
      const w = inch(widthIn), h = (w * tex.image.height) / tex.image.width;
      const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({ map: tex, transparent: true, opacity, side: THREE.DoubleSide, depthWrite: false }));
      m.name = '__cutsheet';
      const c = new THREE.Box3().setFromObject(this.content).getCenter(new THREE.Vector3());
      m.position.copy(c);
      if (plane === 'side') m.rotation.y = Math.PI / 2;
      if (plane === 'top') m.rotation.x = -Math.PI / 2;
      m.userData.cutsheet = true;
      this.scene.add(m);
    });
  }
  moveCutSheet(dx: number, dy: number, dz: number) {
    const m = this.scene.getObjectByName('__cutsheet'); if (m) m.position.add(new THREE.Vector3(inch(dx), inch(dy), inch(dz)));
  }
  clearCutSheet() { const o = this.scene.getObjectByName('__cutsheet'); if (o) this.scene.remove(o); }

  screenshot(): string { this.renderer.render(this.scene, this.camera); return this.renderer.domElement.toDataURL('image/png'); }
}
