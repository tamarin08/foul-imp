import { validPolicy, rulesFor, originPattern } from './policy.mjs';

const host = 'com.monitorimp.bridge';
let port = null;
let revision = 0;
let expiry = null;
let pulse = null;
let watchdog = null;
let pending = Promise.resolve();

function enqueue(action) {
  const job = pending.then(action);
  pending = job.catch(async () => {
    await removeRules('Policy unavailable').catch(() => {});
  });
  return job;
}

async function replaceRules(rules) {
  const existing = await chrome.declarativeNetRequest.getSessionRules();
  if (JSON.stringify(existing) === JSON.stringify(rules)) return;
  await chrome.declarativeNetRequest.updateSessionRules({
    removeRuleIds: existing.map(rule => rule.id), addRules: rules,
  });
}

async function removeRules(reason) {
  clearTimeout(expiry);
  await replaceRules([]);
  await chrome.storage.session.set({status: {reason, targets: [], connected: false}});
}

async function apply(policy, connection) {
  if (connection !== port) return;
  if (!validPolicy(policy, Date.now(), revision)) {
    await removeRules('Waiting for Foul Imp');
    return;
  }
  revision = policy.revision;
  const requested = policy.requested ?? policy.targets;
  const grants = await Promise.all(requested.map(site =>
    chrome.permissions.contains({origins: [originPattern(site)]})));
  const allowed = new Set(requested.filter((_, i) => grants[i]));
  const permitted = policy.targets.filter(site => allowed.has(site));
  const {enabled} = await chrome.storage.local.get('enabled');
  if (!enabled || connection !== port || policy.expires <= Date.now()) {
    await removeRules('Policy expired');
    return;
  }
  await replaceRules(rulesFor(permitted));
  clearTimeout(expiry);
  expiry = setTimeout(() => enqueue(() => removeRules('Policy expired')), Math.max(0, policy.expires-Date.now()));
  await chrome.storage.session.set({status: {
    reason: allowed.size < requested.length ? 'Grant site access from this menu' : policy.reason,
    targets: permitted, requested, connected: true,
  }});
}

function requestPolicy(connection) {
  if (connection !== port) return;
  connection.postMessage({command: 'policy'});
  clearTimeout(watchdog);
  watchdog = setTimeout(() => {
    if (connection === port) stop('Bridge did not respond');
  }, 8000);
}

function stop(reason) {
  const connection = port;
  port = null;
  clearInterval(pulse);
  clearTimeout(watchdog);
  if (connection) connection.disconnect();
  return enqueue(() => removeRules(reason));
}

async function connect() {
  if (port || !(await chrome.storage.local.get('enabled')).enabled || port) return;
  const connection = chrome.runtime.connectNative(host);
  port = connection;
  revision = 0;
  connection.onMessage.addListener(message => {
    if (connection !== port) return;
    if ('policy' in message) {
      clearTimeout(watchdog);
      enqueue(() => apply(message.policy, connection)).catch(() => {});
    }
  });
  connection.onDisconnect.addListener(() => {
    const error = chrome.runtime.lastError;
    if (connection !== port) return;
    port = null;
    clearInterval(pulse);
    clearTimeout(watchdog);
    enqueue(() => removeRules(error ? 'Connect the Chrome bridge in Foul Imp' : 'Bridge disconnected')).catch(() => {});
  });
  requestPolicy(connection);
  pulse = setInterval(() => requestPolicy(connection), 10000);
}

const ready = enqueue(() => removeRules('Waiting for Foul Imp'));
async function wake() {
  await ready;
  if (port) requestPolicy(port);
  else await connect();
}

chrome.alarms.onAlarm.addListener(alarm => {
  if (alarm.name === 'health') wake().catch(() => stop('Bridge unavailable'));
});
chrome.runtime.onStartup.addListener(() => wake().catch(() => stop('Bridge unavailable')));
chrome.permissions.onRemoved.addListener(() => {
  stop('Site access changed').then(wake).catch(() => {});
});
chrome.permissions.onAdded.addListener(() => wake().catch(() => {}));
chrome.storage.onChanged.addListener((changes, area) => {
  if (area !== 'local' || !changes.enabled) return;
  if (changes.enabled.newValue) wake().catch(() => stop('Bridge unavailable'));
  else stop('Site controls off').catch(() => {});
});
chrome.runtime.onMessage.addListener((message, sender, reply) => {
  if (sender.id !== chrome.runtime.id || message?.command !== 'open' || !port) return;
  port.postMessage({command: 'open'});
  reply({sent: true});
});
chrome.alarms.create('health', {periodInMinutes: 0.5});
wake().catch(() => stop('Bridge unavailable'));
