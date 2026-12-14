import { docListFor } from './doclists';
import { knownEstimateKind } from './estimatekinds';

/** What box 1 (Documents) hands the Inspector for one model: the parts list read from the documents and the
 *  kinds of the model's older estimates. */
export const evidenceFor = (name: string) => ({ docList: docListFor(name.replace(/-ALT\d+$/, '')), estimateKind: knownEstimateKind });
