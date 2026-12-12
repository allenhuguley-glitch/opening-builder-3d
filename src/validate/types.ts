export type Status = 'PASS' | 'FAIL' | 'WARN' | 'INFO';
export interface Result {
  suite: string;          // which validator produced it
  subject: string;        // part id or opening name
  check: string;
  status: Status;
  expected?: string;
  measured?: string;
  ref?: string;           // standard / document reference
  note?: string;
}
