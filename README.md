# Yutchi Apps

The public home for Yutchi's macOS and iOS apps, with Japanese and English product pages and support. [yutchiapps.com](https://yutchiapps.com/)

## Build and check

Use Python 3.9 or later and Node.js for the analytics tests.

```sh
python3 scripts/build.py --legacy-redirects
python3 scripts/check_site.py
python3 scripts/check_cloudflare.py
node --test tests/analytics-consent.test.cjs
git diff --check
```

For a local preview, run `python3 -m http.server 8000 --bind 127.0.0.1 --directory dist-cloudflare` and open `http://127.0.0.1:8000/`. Analytics is restricted to the public HTTPS origin and stays off in the local preview.

## Publish from `main`

Cloudflare Workers serves the public site as static assets on the Worker `yutchi-apps`. The build command is `python3 scripts/build.py --cloudflare` and the asset directory is `dist-cloudflare/`, as configured in `wrangler.toml`. Production has been uploaded through Wrangler. From the exact `main` commit to publish, build and check the assets, run `wrangler deploy --dry-run`, then run `wrangler deploy` for the existing Worker. The same command can be run via `npx wrangler` when using Wrangler through npm.

GitHub Pages already publishes `main` from `/`. The checked-in `index.html` files are redirects to the equivalent public pages. Run `python3 scripts/build.py --legacy-redirects` to regenerate them when routes change, and commit the results.

Edit `data/products.json` and `scripts/build.py` for site content. `data/assets-manifest.json` records image provenance and hashes. `data/measurement.json` controls the GA4 ID and consent activation. See the [maintenance guide](docs/maintenance.md) and [measurement operations](docs/measurement.md) for release procedures and reporting checks.
