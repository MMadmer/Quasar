import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { transform } from 'esbuild';

/**
 * Owner decision 12 (0.2.22): the chat toolbar's "Pause for update" button is shown only when an update is waiting, from what the app already
 * knows (the last update check kept on this computer, Control's own kept check). While the agents are paused it shows "Resume agents".
 * /pause-for-update and /resume-agents stay as commands.
 */

const src = p => readFileSync(new URL(p, import.meta.url), 'utf8');

async function load() {
  const { code } = await transform(src('../src/lib/update-waiting.ts'), { loader: 'ts', format: 'esm' });
  return import(`data:text/javascript;base64,${Buffer.from(code).toString('base64')}`);
}
const check = quasarStatus => ({ checkedAt: '2026-11-25T08:00:00Z', quasar: { status: quasarStatus, canInstall: true, message: '' }, engine: { status: 'current', canInstall: false, message: '' } });

test('nothing known, or a check that found nothing, is no update waiting', async () => {
  const { quasarUpdateWaiting } = await load();
  assert.equal(quasarUpdateWaiting(null, null), false);
  assert.equal(quasarUpdateWaiting(undefined, undefined), false);
  assert.equal(quasarUpdateWaiting(check('current'), { engine: { updateAvailable: null } }), false);
  assert.equal(quasarUpdateWaiting(check('error'), { engine: { updateAvailable: { engine: null, app: null } } }), false);
  assert.equal(quasarUpdateWaiting(check('unavailable'), { engine: null }), false);
  assert.equal(quasarUpdateWaiting(check('no-releases'), {}), false);
});

test('a kept check that found a newer Quasar, or Control naming a newer app, is an update waiting', async () => {
  const { quasarUpdateWaiting } = await load();
  assert.equal(quasarUpdateWaiting(check('available'), null), true);
  assert.equal(quasarUpdateWaiting(null, { engine: { updateAvailable: { engine: null, app: '0.2.22' } } }), true);
  assert.equal(quasarUpdateWaiting(check('current'), { engine: { updateAvailable: { engine: null, app: '0.2.22' } } }), true);
});

test('a newer engine alone is not one: it does not end the app, so the agents have nothing to wait for', async () => {
  const { quasarUpdateWaiting } = await load();
  assert.equal(quasarUpdateWaiting(check('current'), { engine: { updateAvailable: { engine: '0.1.68', app: null } } }), false);
});

test('the sidebar update card renders the button only while an update waits or the agents are paused, keeping the chat header clean', () => {
  const card = src('../src/components/SidebarUpdateCard.tsx');
  const sidebar = src('../src/app/Sidebar.tsx');
  const bar = src('../src/components/ChatToolbar.tsx');
  assert.match(sidebar, /<SidebarUpdateCard collapsed=\{collapsed\}\/>/);
  assert.doesNotMatch(bar, /'Pause for update'/, 'moved out of top-right chat header into sidebar');
  assert.match(card, /const updateWaiting = useQuasarUpdateWaiting\(\);/);
  assert.match(card, /if \(!paused && !updateWaiting && !runningJob && !starting\) return null;/);
  assert.match(card, /tr\(isResumeOnly \? 'Resume agents' : 'Update available'\)/);
});

test('the hook reads only kept state: no network, no host call of its own', () => {
  const check_ = src('../src/lib/update-check.ts');
  const hook = check_.slice(check_.indexOf('export function useQuasarUpdateWaiting'), check_.indexOf('/** The last known check result'));
  assert.match(hook, /useNative\(\)/);
  assert.match(hook, /useLastUpdateCheck\(useInstalledVersions\(\)\)/);
  assert.doesNotMatch(hook, /fetch\(|api\.|fetchUpdateCheck/);
});

test('the commands stay: /pause-for-update and /resume-agents, in the chat box and the command palette', () => {
  const chat = src('../src/screens/Chat.tsx');
  assert.match(chat, /text === '\/pause-for-update'/);
  assert.match(chat, /text === '\/resume-agents'/);
  assert.match(chat, /id: 'pause-for-update', label: '\/pause-for-update'/);
  assert.match(chat, /id: 'resume-agents', label: '\/resume-agents'/);
  assert.match(chat, /onPauseForUpdate=\{pauseForUpdate\}/);
  assert.match(chat, /onResumeAfterUpdate=\{resumeAfterUpdate\}/);
});
