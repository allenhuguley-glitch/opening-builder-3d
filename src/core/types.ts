import type { Object3D } from 'three';

/** All authored dimensions are in inches. Scene units are meters (glTF standard). */
export type Category =
  | 'door' | 'frame' | 'hinge' | 'lock' | 'trim' | 'strike' | 'closer'
  | 'exit' | 'protection' | 'threshold' | 'stop' | 'custom';

export interface ParamSpec {
  key: string;
  label: string;
  type: 'number' | 'select' | 'bool';
  default: number | string | boolean;
  unit?: 'in' | 'deg' | '';
  options?: string[];
  min?: number;
  max?: number;
  step?: number;
}

export type Params = Record<string, number | string | boolean>;

/** How a validator measures a published dimension from the built geometry, independently of the builder. */
export type Measure =
  | { kind: 'size'; node: string; axis: 'x' | 'y' | 'z' }
  | { kind: 'dist'; a: string; b: string; axis?: 'x' | 'y' | 'z' }
  | { kind: 'diameter'; node: string; plane: 'xy' | 'xz' | 'yz' }
  /** from the center of node `from` to the min/max face of node `to` along an axis */
  /** from a plate's outer face (side) to the center of another node, e.g. backset from lock front */
  | { kind: 'offset'; face: string; side: 'min' | 'max'; center: string; axis: 'x' | 'y' | 'z' }
  /** clear gap between two nodes: b.min - a.max along an axis */
  | { kind: 'gap'; a: string; b: string; axis: 'x' | 'y' | 'z' }
  | { kind: 'reach'; from: string; to: string; axis: 'x' | 'y' | 'z'; side: 'min' | 'max' };

export type SourceStatus = 'verified' | 'unverified';

export interface PublishedDim {
  key: string;
  label: string;
  value: number;          // inches
  tol: number;            // inches
  measure: Measure;
  source: string;         // document / page the number came from
  status: SourceStatus;   // verified = a person checked it against the cut sheet
}

export interface DocLink {
  kind: 'catalog' | 'template' | 'install' | 'parts' | 'cut sheet';
  title: string;
  url: string;
}

export interface BuiltPart {
  root: Object3D;
  /** Named reference points (scene units), e.g. pivot axes, mounting points. */
  anchors: Record<string, Object3D>;
  /** Optional working-parts driver: t in 0..1 */
  actuate?: (name: string, t: number) => void;
  actions?: string[];
}

export interface PartDef {
  id: string;                // MFR_Series_Part, per project naming convention
  name: string;
  category: Category;
  manufacturer: string;
  series: string;
  description: string;
  params: ParamSpec[];
  published: (p: Params) => PublishedDim[];
  docs: DocLink[];
  build: (p: Params) => BuiltPart;
  /** Notes on assumptions the person should verify. */
  assumptions?: string[];
}
