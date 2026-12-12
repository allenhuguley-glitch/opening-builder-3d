import * as THREE from 'three';
import { GLTFExporter } from 'three/examples/jsm/exporters/GLTFExporter.js';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';

export function download(name: string, data: BlobPart, type = 'application/octet-stream') {
  const a = document.createElement('a');
  a.href = URL.createObjectURL(new Blob([data], { type }));
  a.download = name; a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 5000);
}

/** Export to binary glTF (meters, Y up) — opens in Blender, Revit (via plugins), SketchUp, Twinmotion, Unreal, Unity. */
export async function exportGLB(o: THREE.Object3D, name: string) {
  const exp = new GLTFExporter();
  const glb = await exp.parseAsync(o, { binary: true, onlyVisible: true });
  download(`${name}.glb`, glb as ArrayBuffer, 'model/gltf-binary');
}

export function importGLB(file: File): Promise<THREE.Object3D> {
  return new Promise((res, rej) => {
    const url = URL.createObjectURL(file);
    new GLTFLoader().load(url, (g) => { g.scene.name = file.name; g.scene.userData.building = true; res(g.scene); }, undefined, rej);
  });
}

export function pickFile(accept: string): Promise<File | null> {
  return new Promise((res) => {
    const i = document.createElement('input'); i.type = 'file'; i.accept = accept;
    i.onchange = () => res(i.files?.[0] ?? null); i.click();
  });
}
