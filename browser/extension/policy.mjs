export const sites = ['youtube.com', 'www.youtube.com', 'youtu.be', '*.youtube.com'];
export const originPattern = site => `*://${site}/*`;

export function validPolicy(value, now, lastRevision = 0) {
  return value?.version === 1 && Number.isSafeInteger(value.revision) &&
    value.revision >= lastRevision && value.revision <= now + 1000 &&
    Number.isSafeInteger(value.expires) && value.expires > now && value.expires <= now + 46000 &&
    typeof value.reason === 'string' && value.reason.length <= 160 &&
    Array.isArray(value.targets) && value.targets.length <= sites.length &&
    value.targets.every(site => sites.includes(site));
}

export function rulesFor(targets) {
  return [...new Set(targets)].map(site => {
    const host = site === '*.youtube.com'
      ? '([a-z0-9-]+\\.)+youtube\\.com'
      : site.replaceAll('.', '\\.');
    return {
      id: 1 + sites.indexOf(site), priority: 1,
      action: { type: 'redirect', redirect: { extensionPath: '/blocked.html' } },
      condition: {
        regexFilter: `^https?://${host}(:[0-9]+)?/`,
        isUrlFilterCaseSensitive: false,
        resourceTypes: ['main_frame'],
      },
    };
  });
}
