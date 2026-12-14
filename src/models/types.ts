import type * as THREE from 'three';
export interface ModelJob { family: string; name: string; part_number?: string; finish?: string; [k: string]: unknown }
export interface Manifest {
  family: string; part_number?: string; finish?: string; source?: string; built_from?: string; definition_version?: number; estimates?: string[];
  motions?: Record<string, { type: 'rotate' | 'translate' | 'pose'; axis: number[]; origin?: number[]; range_deg?: number[]; range_in?: number[] }>;
  linkage?: { S: [number, number]; F: [number, number]; L1: number; L2: number; sign: number; main: string; fore: string; frame_parts: string[]; hold_open_deg: number };
  published?: { label: string; value: number; tol: number; measure: Record<string, string | number> }[];
  /** Parts-manual check written by the Blender family: every manual item and whether the model has it. */
  parts_check?: { manual: { item: string; description: string; part_number: string; qty: number; status: string; objects: string[] }[]; not_in_manual: { item: string; description: string; part_number: string; source: string; objects: string[] }[]; untagged: string[] };
  /** Parts check for products with no parts manual (hinges, flat goods, extrusions): rows read from the cut sheet,
   *  template, catalog and installation instructions. Same row shape as parts_check.manual. */
  doc_check?: { sources: string[]; rows: { item: string; description: string; part_number: string; qty: number; status: string; objects: string[] }[]; untagged: string[] };
  mounts?: Record<string, number[]>;
  geometry?: Record<string, { non_manifold: number; dims_in: number[]; component: string; item: string }>;
  job?: ModelJob;
  /** Dimensions table: every value the model was built from and where it came from (part definitions). */
  values?: { key: string; label: string; unit: string; required: boolean; value: unknown; from: string; where: string }[];
  /** Set when a person edited the model: what it was made from and what changed. */
  edit?: { of: string; kind: 'alternate' | 'version'; date: string; verified_original: boolean; changes: { key: string; label: string; old: unknown; new: unknown }[] };
  bevel_slope?: number;
  /** Part placements solved by the skill's own pose() at each door angle (Blender inches, rotation about Z). */
  poses?: { deg: number[]; parts: Record<string, number[][]> };
}
export interface LoadedModel { name: string; scene: THREE.Group; manifest: Manifest; origin: 'prebuilt' | 'generated' }

