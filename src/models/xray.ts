import * as THREE from 'three';
/**
 * X-ray views (person, 12/13: "x-ray version of each model so the internal workings show while animating").
 * Each Blender model family names its enclosing parts: covers, cases, rails, hinge leaves. In x-ray those turn
 * see-through (shell = nearly clear, casing = half clear, for a body inside a cover) and every other part stays
 * solid, so the moving parts inside can be watched while the model animates. Names are the Blender object names
 * (the glTF loader turns spaces into underscores). Families with nothing inside (plates, thresholds) have no rules.
 */
type Rule = { shell?: RegExp; casing?: RegExp };
const LEAVES: Rule = { shell: /^(Door|Frame)_Leaf$/ };
export const XRAY_RULES: Record<string, Rule> = {
  hinge_5k: LEAVES,
  hinge_mck_types: LEAVES,
  hinge_mck_5k: LEAVES,
  hinge_qc: LEAVES,
  hinge_pemko_fm: { shell: /^Cap$/ },
  lever_trim: { shell: /^Rose$/ },
  lever_sargent_lnl: { shell: /^Rose$/ },
  lever_sargent_lna: { shell: /^Rose$/ },
  lever_sargent_lna_v07: { shell: /^Rose$/ },
  lever_sargent_lnb: { shell: /^Rose$/ },
  lever_sargent_lnl_v07: { shell: /^Rose$/ },
  lever_sargent_lnp_v02: { shell: /^Rose$/ },
  lever_sargent_lne_v02: { shell: /^Rose$/ },
  lever_sargent_lnf_v02: { shell: /^Rose$/ },
  lever_sargent_lnf_v03: { shell: /^Rose$/ },
  lever_sargent_lnf_v04: { shell: /^Rose$/ },
  lever_sargent_lnf_v05: { shell: /^Rose$/ },
  lever_sargent_lnj_v02: { shell: /^Rose$/ },
  closer_351: { shell: /^Cover(_Ledge)?$/, casing: /^Closer_Body$/ },
  closer_281: { shell: /^Cover(_Ledge)?$/, casing: /^Closer_Body$/ },
  closer_dc8000: { shell: /^Cover$/, casing: /^Closer_Body$/ },
  lock_8200: { shell: /^(Case|Cap_Plate|Body_Label)$/, casing: /^(Lock_Front|Armor_Front)$/ },
  lock_ml2000: { shell: /^(Case|Case_Cap)$/, casing: /^(Lock_Front|Armor_Front)$/ },
  lock_10x: { shell: /^(Body_Cover|Lock_Body|Latch_Tube|Spring_Housing_(In|Out)|(Inside_|Outside_)?Rose(_Inside|_Outside)?)$/ },
  exit_80: { shell: /(^80_Rail$|Chassis_Cover$|^80_End_Cap$|^80_Push_Pad$|^Chassis_Blank$|_Lever_Trim_Case$)/ },
};

/** Tag the meshes of a loaded model: userData.xray = 'shell' | 'casing'. Set pieces are tagged per piece. */
export function tagXray(scene: THREE.Object3D, family?: string) {
  const r = family ? XRAY_RULES[family] : undefined;
  scene.traverse((o) => {
    const n = o.name.replace(/^(Outside|Inside)[ _]/, '');   // set trim pieces are renamed "<side> <name>"
    // a part's own tag from the family script (glTF extra obm_xray) wins over the name patterns above
    const own = o.userData.obm_xray === 'shell' || o.userData.obm_xray === 'casing' ? o.userData.obm_xray as 'shell' | 'casing' : '';
    const k = own || (r?.shell?.test(n) ? 'shell' : r?.casing?.test(n) ? 'casing' : '');
    if (!k) return;
    // the part's own mesh(es); screws and other parts parented to it keep their own look
    o.traverse((c) => { if ((c as THREE.Mesh).isMesh && (c === o || !c.userData.obm_component)) c.userData.xray = k; });
  });
}

export const XRAY_OPACITY = { shell: 0.12, casing: 0.35 } as const;
/** Translucent copy of a material for x-ray (kept on userData so toggling restores the original). */
export function xrayMaterial(base: THREE.Material, kind: 'shell' | 'casing'): THREE.Material {
  const x = base.clone() as THREE.MeshStandardMaterial;
  x.transparent = true; x.opacity = XRAY_OPACITY[kind]; x.depthWrite = false;
  if ('emissive' in x) { x.emissive = new THREE.Color(kind === 'shell' ? 0x2a5d8a : 0x3a3a3a); x.emissiveIntensity = 0.25; }
  return x;
}
