import assert from 'node:assert/strict';

function signal() {
  const listeners = [];
  return {addListener: fn => listeners.push(fn), emit: (...args) => listeners.forEach(fn => fn(...args))};
}
const storageChange = signal();
const connection = {onMessage:signal(), onDisconnect:signal(), postMessage(){}, disconnect(){this.onDisconnect.emit();}};
let enabled = true;
let sessionRules = [{id:9}];
let status = {};
const initialRules = [];
globalThis.chrome = {
  runtime:{connectNative:()=>connection, onStartup:signal(), onMessage:signal()},
  alarms:{create(){},onAlarm:signal()},
  permissions:{contains:async ({origins})=>origins.includes('*://youtube.com/*'),onAdded:signal(),onRemoved:signal()},
  storage:{onChanged:storageChange,local:{get:async()=>({enabled})},session:{set:async value=>{status=value.status;}}},
  declarativeNetRequest:{
    getSessionRules:async()=>sessionRules,
    updateSessionRules:async ({removeRuleIds,addRules=[]})=>{
      initialRules.push([...removeRuleIds]);
      sessionRules = sessionRules.filter(rule=>!removeRuleIds.includes(rule.id)).concat(addRules);
    },
  },
};
const flush = ()=>new Promise(resolve=>setImmediate(resolve));
await import('./extension/worker.js');
await flush();
assert.deepEqual(initialRules[0],[9]);
const now = Date.now();
const policy = {version:1,revision:now,targets:['youtube.com','youtu.be'],reason:'Focus',expires:now+45000};
connection.onMessage.emit({policy});
await flush();
assert.deepEqual(status.targets,['youtube.com']);
assert.equal(sessionRules.length,1);
connection.onMessage.emit({policy:{...policy,targets:[],revision:now+1}});
await flush();
assert.equal(sessionRules.length,0);
connection.onMessage.emit({policy:{...policy,revision:now+2}});
await flush();
assert.equal(sessionRules.length,1);
connection.onDisconnect.emit();
await flush();
assert.equal(sessionRules.length,0);
chrome.runtime.onStartup.emit();
await flush();
connection.onMessage.emit({policy:{...policy,revision:now+3}});
await flush();
assert.equal(sessionRules.length,1);
enabled=false;
storageChange.emit({enabled:{newValue:false}},'local');
await flush();
assert.equal(sessionRules.length,0);
assert.equal(status.reason,'Site controls off');
console.log('Worker clears inherited rules, respects grants, and releases on allow, disconnect and disable.');
