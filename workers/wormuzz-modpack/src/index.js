/** @typedef {{ ASSETS: Fetcher; COUNTERS?: KVNamespace; ADMIN_KEY?: string; GIT_REPO: string; GIT_BRANCH: string }} Env */

const SITE_DIR = 'Сайт';
const SEEN_TTL = 30 * 24 * 60 * 60;
const BOT_UA = /bot|crawl|spider|slurp|facebookexternal|pingdom|uptime|headless/i;

/**
 * Serve installer/Сайт from Workers Assets (deployed from git).
 * index.html also fetched from GitHub raw so the live site tracks git
 * within ~5 min even before the next wrangler deploy finishes.
 *
 * /api/ver — счётчики посетителей в футере: { ok, views, unique }.
 * Просмотр пишется на каждый вызов от «человеческого» UA; уникальный —
 * один раз за SEEN_TTL по хешу IP+UA (сырой IP не хранится).
 * По странам (cf.country) пишутся cv:<CC> и cu:<CC>.
 * Путь называется /api/ver, а не /api/counter: старое имя режется
 * адблокерами (ERR_BLOCKED_BY_ADBLOCKER). /api/counter — alias.
 *
 * /api/stats?key=ADMIN_KEY — приватная сводка по странам для админа
 * (JSON; format=html — простая страница). Ключ — Worker secret ADMIN_KEY.
 */
export default {
  /** @param {Request} request @param {Env} env @param {ExecutionContext} ctx */
  async fetch(request, env, ctx) {
    const url = new URL(request.url);
    let path = url.pathname;

    if (path === '/api/ver' || path === '/api/counter') return handleCounter(request, env);
    if (path === '/api/stats') return handleStats(request, env, url);

    if (path === '/') path = '/index.html';

    if (path === '/index.html') {
      const live = await fetchSiteFromGit(env, 'index.html', ctx);
      if (live.ok) return patchIndexHtml(live);
    }

    const asset = await env.ASSETS.fetch(request);
    if (asset.status !== 404) {
      return path === '/index.html' ? patchIndexHtml(asset) : asset;
    }

    if (path !== '/index.html') {
      const file = path.replace(/^\//, '');
      const live = await fetchSiteFromGit(env, file, ctx);
      if (live.ok) return live;
    }

    return asset;
  },
};

/**
 * Инкремент счётчиков и возврат текущих значений.
 * Запросы ботов и не-GET только читают значения.
 * Если KV-биндинг не подключён — 503, чтобы футер оставил «—».
 * @param {Request} request @param {Env} env
 */
async function handleCounter(request, env) {
  const kv = env.COUNTERS;
  if (!kv) return counterJson({ ok: false, reason: 'kv-not-bound' }, 503);

  const ua = request.headers.get('user-agent') || '';
  const human = request.method === 'GET' && !BOT_UA.test(ua);

  try {
    if (human) {
      const cc = (request.cf && request.cf.country) || 'XX';
      const views = await kvBump(kv, 'views');
      await kvBump(kv, 'cv:' + cc);
      const ip = request.headers.get('cf-connecting-ip') || 'noip';
      const seenKey = 'seen:' + (await digestHex(ip + '|' + ua));
      if ((await kv.get(seenKey)) === null) {
        await kv.put(seenKey, '1', { expirationTtl: SEEN_TTL });
        const unique = await kvBump(kv, 'unique');
        await kvBump(kv, 'cu:' + cc);
        return counterJson({ ok: true, views, unique });
      }
      return counterJson({ ok: true, views, unique: await kvGetNum(kv, 'unique') });
    }
    const [views, unique] = await Promise.all([
      kvGetNum(kv, 'views'),
      kvGetNum(kv, 'unique'),
    ]);
    return counterJson({ ok: true, views, unique });
  } catch (e) {
    // KV write-limit и прочие сбои: отдаём последние значения, инкремент пропускаем.
    const [views, unique] = await Promise.all([
      kvGetNum(kv, 'views').catch(() => 0),
      kvGetNum(kv, 'unique').catch(() => 0),
    ]);
    return counterJson({ ok: false, reason: 'kv-error', views, unique });
  }
}

/**
 * Приватная сводка по странам. Доступ по секрету ADMIN_KEY
 * (?key=… или заголовок x-admin-key). format=html — простая страница.
 * @param {Request} request @param {Env} env @param {URL} url
 */
async function handleStats(request, env, url) {
  const kv = env.COUNTERS;
  if (!kv) return counterJson({ ok: false, reason: 'kv-not-bound' }, 503);

  const key = url.searchParams.get('key') || request.headers.get('x-admin-key') || '';
  if (!env.ADMIN_KEY || key !== env.ADMIN_KEY) {
    return counterJson({ ok: false, reason: 'forbidden' }, 403);
  }

  const [views, unique] = await Promise.all([
    kvGetNum(kv, 'views'),
    kvGetNum(kv, 'unique'),
  ]);

  const cvList = await kv.list({ prefix: 'cv:' });
  const cuList = await kv.list({ prefix: 'cu:' });
  const countries = {};
  for (const { name } of [...cvList.keys, ...cuList.keys]) {
    const cc = name.slice(3);
    if (!countries[cc]) countries[cc] = { cc, views: 0, unique: 0 };
  }
  await Promise.all([
    ...cvList.keys.map(async ({ name }) => {
      countries[name.slice(3)].views = await kvGetNum(kv, name);
    }),
    ...cuList.keys.map(async ({ name }) => {
      countries[name.slice(3)].unique = await kvGetNum(kv, name);
    }),
  ]);
  const rows = Object.values(countries).sort((a, b) => b.unique - a.unique || b.views - a.views);

  if (url.searchParams.get('format') === 'html') {
    return statsHtml({ views, unique }, rows);
  }
  return counterJson({ ok: true, totals: { views, unique }, countries: rows });
}

/** @param {{views:number, unique:number}} totals @param {{cc:string,views:number,unique:number}[]} rows */
function statsHtml(totals, rows) {
  const trs = rows
    .map(
      (r) =>
        `<tr><td>${r.cc}</td><td>${r.unique.toLocaleString('ru-RU')}</td>` +
        `<td>${r.views.toLocaleString('ru-RU')}</td></tr>`,
    )
    .join('\n');
  const html = `<!doctype html><html lang="ru"><head><meta charset="utf-8">
<meta name="robots" content="noindex"><title>Статистика — wormuzz-modpack</title>
<style>body{background:#111214;color:#e8e6e3;font:15px/1.5 system-ui,sans-serif;padding:2rem;max-width:560px;margin:auto}
h1{font-size:1.2rem}table{border-collapse:collapse;width:100%}td,th{border-bottom:1px solid #333;padding:.4rem .6rem;text-align:left}
th{color:#9a958d;font-weight:600}td:first-child{font-weight:700}</style></head><body>
<h1>Статистика посещений</h1>
<p>Уникальных: <b>${totals.unique.toLocaleString('ru-RU')}</b> · Просмотров: <b>${totals.views.toLocaleString('ru-RU')}</b></p>
<table><tr><th>Страна</th><th>Уникальных</th><th>Просмотров</th></tr>
${trs || '<tr><td colspan="3">пока нет данных</td></tr>'}
</table></body></html>`;
  return new Response(html, {
    headers: {
      'Content-Type': 'text/html; charset=utf-8',
      'Cache-Control': 'no-store',
      'X-Robots-Tag': 'noindex',
    },
  });
}

/** @param {KVNamespace} kv @param {string} key */
async function kvGetNum(kv, key) {
  const v = await kv.get(key);
  return v === null ? 0 : Number(v) || 0;
}

/** @param {KVNamespace} kv @param {string} key */
async function kvBump(kv, key) {
  const n = (await kvGetNum(kv, key)) + 1;
  await kv.put(key, String(n));
  return n;
}

/** @param {string} text */
async function digestHex(text) {
  const buf = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(text));
  return [...new Uint8Array(buf)].map((b) => b.toString(16).padStart(2, '0')).join('');
}

/** @param {Record<string, unknown>} body @param {number} [status] */
function counterJson(body, status = 200) {
  return new Response(JSON.stringify(body), {
    status,
    headers: {
      'Content-Type': 'application/json; charset=utf-8',
      'Cache-Control': 'no-store',
    },
  });
}

/**
 * Патч отдаваемого index.html: если в нём ещё старый путь счётчика
 * `/api/counter` (устаревший asset до перевыкладки из git), заменяем на
 * `/api/ver` — иначе fetch из футера резали адблокеры. No-op на новом html.
 * @param {Response} resp
 */
async function patchIndexHtml(resp) {
  const html = await resp.text();
  if (!html.includes('/api/counter')) return new Response(html, resp);
  const headers = new Headers(resp.headers);
  headers.delete('content-length');
  headers.delete('content-encoding');
  return new Response(html.replaceAll('/api/counter', '/api/ver'), {
    status: resp.status,
    statusText: resp.statusText,
    headers,
  });
}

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
