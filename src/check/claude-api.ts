import Anthropic from '@anthropic-ai/sdk';
import { betaTool } from '@anthropic-ai/sdk/helpers/beta/json-schema';
import type { CheckRequest, CheckResult } from './check';
import { INSTRUCTIONS, parseResult } from './check';

/** Check this part through the Claude API with the user's own key (stored on this computer only).
 *  Claude reads the request, searches and reads manufacturer documents on the web, and returns a fix
 *  through the submit_fix tool. Nothing is applied here: the result becomes a proposal for approval. */
const KEY = 'obm.anthropicKey';
export const apiKey = () => localStorage.getItem(KEY) ?? '';
export const setApiKey = (k: string) => (k ? localStorage.setItem(KEY, k.trim()) : localStorage.removeItem(KEY));

export async function askClaudeApi(req: CheckRequest, screenshotPng?: string): Promise<CheckResult> {
  const key = apiKey();
  if (!key) throw new Error('No Claude API key set (Changes tab > Claude settings).');
  // the desktop app sends through its native HTTP client (no browser CORS limits)
  let fetchImpl: typeof fetch | undefined;
  try { fetchImpl = (await import('@tauri-apps/plugin-http')).fetch as unknown as typeof fetch; } catch { fetchImpl = undefined; }
  const client = new Anthropic({ apiKey: key, dangerouslyAllowBrowser: true, ...(fetchImpl ? { fetch: fetchImpl } : {}) });

  let result: CheckResult | null = null;
  let lastError = '';
  const submit = betaTool({
    name: 'submit_fix',
    description: 'Return the checked part: what was wrong, every changed value with the document and page it came from, and the complete fixed part definition (or family script). Call exactly once when done.',
    inputSchema: {
      type: 'object',
      properties: {
        summary: { type: 'string', description: 'What was wrong and what was changed, in plain words.' },
        verdict: { type: 'string', enum: ['fixed', 'already_correct', 'need_documents'] },
        changes: {
          type: 'array',
          items: {
            type: 'object',
            properties: { key: { type: 'string' }, label: { type: 'string' }, old: { type: 'string' }, new: { type: 'string' }, where: { type: 'string', description: 'Document title, page and URL' } },
            required: ['key', 'label', 'old', 'new', 'where'], additionalProperties: false,
          },
        },
        definition_json: { type: 'string', description: 'The complete fixed part definition as JSON text (definition families). Empty if not changed.' },
        script: { type: 'string', description: 'The complete fixed family script (script families only). Empty if not changed.' },
        sources: { type: 'array', items: { type: 'string' } },
      },
      required: ['summary', 'verdict', 'changes', 'definition_json', 'script', 'sources'],
      additionalProperties: false,
    },
    run: async (input) => {
      try { result = parseResult(input, req); return 'Received. Thank you.'; } catch (e) { lastError = String(e); return [{ type: 'text', text: `Not accepted: ${lastError}. Fix it and call submit_fix again.` }]; }
    },
  });

  const content: Anthropic.Beta.BetaContentBlockParam[] = [];
  if (screenshotPng) content.push({ type: 'image', source: { type: 'base64', media_type: 'image/png', data: screenshotPng } });
  content.push({ type: 'text', text: `${INSTRUCTIONS}\n\nCheck request (JSON):\n${JSON.stringify(req, null, 1)}\n\nWhen done, call submit_fix.` });

  const runner = client.beta.messages.toolRunner({
    model: 'claude-opus-5-5',
    max_tokens: 64000,
    stream: true,
    max_iterations: 30,
    thinking: { type: 'adaptive' },
    output_config: { effort: 'high' },
    betas: ['server-side-fallback-2026-07-01'],
    fallbacks: 'default',
    tools: [submit, { type: 'web_search_20260318', name: 'web_search', max_uses: 12 }, { type: 'web_fetch_20260318', name: 'web_fetch', max_uses: 20 }],
    messages: [{ role: 'user', content }],
  });
  for await (const stream of runner) {
    const m = await stream.finalMessage();
    if (m.stop_reason === 'refusal') throw new Error('Claude declined this request.');
    if (result) break;
  }
  if (!result) throw new Error(lastError || 'Claude finished without returning a fix.');
  return result;
}
