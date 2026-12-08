# wormuzz-modpack.org

Static root: `installer/Сайт/` in git.

## Auto-deploy (after one-time setup)

Push to `main` when `installer/Сайт/**` or `workers/wormuzz-modpack/**` changes
→ GitHub Action `.github/workflows/deploy-modpack-site.yml` runs `wrangler deploy`.

Live `index.html` is also fetched from GitHub raw on branch `main` (`wrangler.toml` `[vars].GIT_BRANCH`).

## One-time GitHub secrets (repo wormuzz-modpack)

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
