import {originPattern} from './policy.mjs';

const toggle = document.querySelector('#toggle');
const status = document.querySelector('#status');
let enabled = false;

async function render() {
  enabled = Boolean((await chrome.storage.local.get('enabled')).enabled);
  const snapshot = (await chrome.storage.session.get('status')).status;
  toggle.textContent = enabled ? 'Turn site controls off' : 'Turn site controls on';
  toggle.disabled = false;
  status.textContent = enabled
    ? (snapshot?.reason || 'Connecting to Foul Imp') + (snapshot?.targets?.length ? ` · ${snapshot.targets.length} active rules` : '')
    : 'Site controls are off.';
}

toggle.addEventListener('click', async () => {
  toggle.disabled = true;
  await chrome.storage.local.set({enabled: !enabled});
  if (enabled) {
    const rules = await chrome.declarativeNetRequest.getSessionRules();
    await chrome.declarativeNetRequest.updateSessionRules({removeRuleIds: rules.map(rule => rule.id)});
  }
  await render();
});
document.querySelector('#grant').addEventListener('click', async () => {
  const origins = [...document.querySelectorAll('input:checked')].map(input => originPattern(input.value));
  if (!origins.length) {
    status.textContent = 'Choose at least one site.';
    return;
  }
  const granted = await chrome.permissions.request({origins});
  status.textContent = granted ? 'Site access granted. Turn on controls when ready.' : 'Site access was not granted.';
});
chrome.storage.onChanged.addListener(() => render());
render();
