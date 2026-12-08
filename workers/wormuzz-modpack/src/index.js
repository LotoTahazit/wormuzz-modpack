/** @typedef {{ ASSETS: Fetcher; GIT_REPO: string; GIT_BRANCH: string }} Env */

const SITE_DIR = 'Сайт';

/**
 * Serve installer/Сайт from Workers Assets (deployed from git).
 * index.html also fetched from GitHub raw so the live site tracks git
 * within ~5 min even before the next wrangler deploy finishes.
 */
export default {
  /** @param {Request} request @param {Env} env @param {ExecutionContext} ctx */
  async fetch(request, env, ctx) {
    const url = new URL(request.url);
    let path = url.pathname;
    if (path === '/') path = '/index.html';

    if (path === '/index.html') {
      const live = await fetchSiteFromGit(env, 'index.html', ctx);
      if (live.ok) return live;
    }

    const asset = await env.ASSETS.fetch(request);
    if (asset.status !== 404) return asset;

    if (path !== '/index.html') {
      const file = path.replace(/^\//, '');
      const live = await fetchSiteFromGit(env, file, ctx);
      if (live.ok) return live;
    }

    return asset;
  },
};

/** @param {Env} env @param {string} file @param {ExecutionContext} ctx */
async function fetchSiteFromGit(env, file, ctx) {
  const repo = env.GIT_REPO || 'LotoTahazit/wormuzz-modpack';
  const branch = env.GIT_BRANCH || 'main';
  const ghUrl =
    `https://raw.githubusercontent.com/${repo}/${branch}/installer/${SITE_DIR}/${file}`;

  const cache = caches.default;
  const cacheKey = new Request(ghUrl, { method: 'GET' });
  const hit = await cache.match(cacheKey);
  if (hit) return hit;

  const upstream = await fetch(ghUrl, {
    headers: { 'User-Agent': 'wormuzz-modpack-worker' },
    cf: { cacheTtl: 300, cacheEverything: true },
  });
  if (!upstream.ok) return upstream;

  const body = await upstream.arrayBuffer();
  const type = contentType(file);
  const out = new Response(body, {
    status: 200,
    headers: {
      'Content-Type': type,
      'Cache-Control': 'public, max-age=300',
    },
  });
  ctx.waitUntil(cache.put(cacheKey, out.clone()));
  return out;
}

/** @param {string} file */
function contentType(file) {
  if (file.endsWith('.html')) return 'text/html; charset=utf-8';
  if (file.endsWith('.ico')) return 'image/x-icon';
  if (file.endsWith('.png')) return 'image/png';
  if (file.endsWith('.css')) return 'text/css';
  if (file.endsWith('.js')) return 'text/javascript';
  if (file.endsWith('.xml')) return 'application/xml; charset=utf-8';
  if (file.endsWith('.txt')) return 'text/plain; charset=utf-8';
  return 'application/octet-stream';
}
