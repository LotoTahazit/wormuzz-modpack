# wormuzz-modpack.org

Static root: `installer/Сайт/` in git.

## Auto-deploy (after one-time setup)

Push to any configured branch when `installer/Сайт/**` changes
→ deploys **that exact commit** (`github.sha`), not a fixed branch name.

## One-time GitHub secrets (repo wormuzz-mod)

| Secret | Value |
|--------|--------|
| `CLOUDFLARE_API_TOKEN` | API token with **Workers Scripts Edit** (+ **Cache Purge** if purge step used) |
| `CLOUDFLARE_ACCOUNT_ID` | `7bf585471a6138a979f3af05c6eefb58` |
| `CLOUDFLARE_ZONE_ID` | optional; zone id for wormuzz-modpack.org → instant cache purge |

## Manual deploy

```bash
cd workers/wormuzz-modpack
npx wrangler deploy
```

Worker name `wormuzz-modpack` matches existing production service.
`index.html` is also read from GitHub raw (branch in wrangler.toml `[vars]`) between deploys.

## Assets not in git yet

Add once to `installer/Сайт/`: `favicon.ico`, `banner.png`, `assets/bg-tank-dark.png`
(see `installer/Сайт/assets/README.txt`).
