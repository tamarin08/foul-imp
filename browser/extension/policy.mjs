const domain = /^(?:\*\.)?(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z][a-z0-9-]{0,61}[a-z0-9]$/;
function validSites(sites) {
  return Array.isArray(sites) && sites.length <= 100 &&
    sites.every(site => typeof site === 'string' && site.length <= 253 && domain.test(site)) &&
    new Set(sites).size === sites.length;
}
export const originPattern = site => `*://${site}/*`;

export function validPolicy(value, now, lastRevision = 0) {
  return value?.version === 1 && Number.isSafeInteger(value.revision) &&
    value.revision >= lastRevision && value.revision <= now + 1000 &&
    Number.isSafeInteger(value.expires) && value.expires > now && value.expires <= now + 46000 &&
    typeof value.reason === 'string' && value.reason.length <= 160 &&
    validSites(value.targets) && (value.requested === undefined ||
      (validSites(value.requested) && value.targets.every(site => value.requested.includes(site))));
}

export function rulesFor(targets) {
  return [...new Set(targets)].map((site, index) => {
    const wildcard = site.startsWith('*.');
    const name = (wildcard ? site.slice(2) : site).replaceAll('.', '\\.');
    const host = (wildcard ? '([a-z0-9-]+\\.)+' : '') + name;
    return {
      id: 1 + index, priority: 1,
      action: { type: 'redirect', redirect: { extensionPath: '/blocked.html' } },
      condition: {
        regexFilter: `^https?://${host}(:[0-9]+)?/`,
        isUrlFilterCaseSensitive: false,
        resourceTypes: ['main_frame'],
      },
    };
  });
}
