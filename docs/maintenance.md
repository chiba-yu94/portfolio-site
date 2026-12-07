# Maintaining Yutchi Apps

## Update product information

Edit `data/products.json`, then run the generator and checker from the repository root:

```sh
python3 scripts/build.py --legacy-redirects
python3 scripts/check_site.py
python3 scripts/check_cloudflare.py
git diff --check
```

Keep every required localized field complete in both `ja` and `en`: names, summaries, features, limitations, privacy descriptions, audience and problem statements, FAQs, support notes, OS requirements, languages, pricing text, and screenshot alternative text. Product names may legitimately match across languages. English copy should accurately explain Japan-only availability where applicable.

Regional `store_urls`, `availability`, and `prices` must agree with verified Apple information. Japanese pages use Japan's listing and currency. English pages use the US listing when available, otherwise the verified Japanese listing. Do not imply worldwide distribution from one available region.

Do not edit generated `index.html` files as the source of a change; the next build would overwrite those edits. Shared page structure belongs in `scripts/build.py`; visual changes belong in `styles.css`, and optional interactions belong in `site.js`.

## Add an app or confirm a release

1. Confirm the app is publicly available on its actual App Store page and Apple's public lookup response. An accepted build, review submission, or approval email alone is insufficient.
2. Verify its name, public version, supported devices and OS, regions, pricing and purchase model, capabilities, limitations, and privacy characteristics. Record the verification date and public source URLs in the catalog.
3. Add a complete product object with a unique stable `id`, both language versions, regional store URLs and prices, and approved assets. Use the existing product records as the schema reference.
4. Add the app's canonical support and privacy URLs. Keep previously distributed URLs reachable through redirects where the site controls them.
5. Build, run the checker, and visually review both language versions on desktop and mobile before publishing.

Only verified released apps belong in the public catalog. The standalone Perchaps beta privacy policy at `/itsutsuki/privacy/` is maintained separately from the generated catalog. It stays outside the catalog sitemap and generated-page checks.

Never invent reviews, ratings, awards, download counts, or security guarantees. SoftwareApplication structured data must reflect the verified regional product record. Do not add aggregate ratings or review markup without a separately authorized, verifiable source and an explicit review of the checker rules.

## Replace icons or screenshots

Reuse approved public App Store assets when possible. Use images that match the public version, and avoid customer notes, private filenames, credentials, unrelated brands, or unpublished app screens.

- Save website assets under `assets/` with stable, descriptive names.
- Add or update their entries in `data/assets-manifest.json`, including public source URLs or an accurate generated-artwork provenance note and the SHA-256 of the exact committed file.
- For screenshots, set the actual pixel width and height in the catalog, and provide useful Japanese and English alt text. Decorative repeated icons may use an empty HTML alt attribute when their name appears next to them.
- Preserve aspect ratios. PNG, JPEG, and GIF dimensions are supported by the dependency-free checker.
- Keep original generation prompts and private audit material outside this public repository. Include only approved public artwork and appropriate provenance here.

Compute a file's SHA-256 using Python's standard library:

```sh
python3 -c 'import hashlib,pathlib; p=pathlib.Path("assets/example.png"); print(hashlib.sha256(p.read_bytes()).hexdigest())'
```

Changing a file without updating its recorded hash intentionally fails validation. Do not update a hash merely to silence a failure without checking the replacement asset.

## Support and privacy policies

The public support contact comes from `data/products.json`. Regenerate both language versions after a contact change. Support links open the visitor’s email app. The Tabiji demand test has a separate signup endpoint documented below. Optional website measurement is controlled separately through `data/measurement.json`, requires explicit activation approval and the [measurement review and validation procedure](measurement.md). Do not infer application analytics from this website setting.

Use the public `yutchiapps.com` support and privacy URLs in new links. Keep old URLs reachable, and review support metadata and in-app links separately.

Preserve the original meaning, established date, provider identity, and product-specific data-handling statements of an existing policy. A support-address-only update should say that the contact changed, identify the change date, and leave the substantive clauses unchanged. Do not turn different apps' policies into a generic promise. Review both language versions against the original policy and keep translations labeled where appropriate.

Use Git history to retain a reviewable record of changes. Do not rewrite historical versions, legal identities, authentication addresses, or unrelated personal contact details as part of a public support migration. Never commit credentials, private paths, raw audit exports, customer data, or private repository files.

## Validate generated output

The static checker covers:

- Unique titles, HTML language, canonical URL, meta description, and reciprocal Japanese/English/default hreflang targets for every generated page.
- One H1 and semantic main, unique anchors, image alt attributes and dimensions, and undistorted image aspect ratios.
- Every local href, src, and srcset file and named anchor, including app-specific policy and support links.
- Valid JSON-LD, product metadata and regional offers matching the catalog, and no unverified aggregate rating or review markup.
- Complete required catalog translations, released status, valid Apple URLs and verification sources, and exclusion of the unreleased product and unrelated brands.
- Sitemap coverage, robots sitemap declaration, `.nojekyll`, asset-manifest hashes, and manifest coverage of rendered images.

This is a local consistency check, not live release verification, a complete accessibility audit, or a legal review. Also inspect keyboard navigation, image loading, narrow layouts, language switching, filters without JavaScript, and the actual public support links. No external service is contacted by the checker.

After changing the generator, build twice and compare the generated output to confirm reproducibility. Review the actual diff, including generated pages and metadata. Check that no stale pages, unverified app entries, or unintended routes were introduced.

## Publish and roll back

Cloudflare Workers serves `dist-cloudflare/` on `yutchiapps.com`. Build the reviewed `main` commit and verify it locally. Check `wrangler deploy --dry-run` before publishing through Wrangler. Verify that the public site loads its own assets and that the affected English and Japanese routes respond.

GitHub Pages deploys the repository root on `main`. Keep `.nojekyll` and the generated redirect files in place. After a route change, check the Pages deployment and open the old paths to verify that they reach the corresponding public URLs.

For rollback, revert the affected commit and rebuild the desired Cloudflare version, or use the previous deployment in the existing Worker's dashboard. For a legacy redirect change, revert the affected commit on `main` and let GitHub Pages redeploy it.

## Tabiji demand test

The independent pages are `/tabiji/`, `/es/tabiji/`, and `/en/tabiji/`. Edit their copy in `data/tabiji.json`. The generator keeps the LPs and their GitHub Pages redirects at `noindex` and excludes them from the sitemap until the product decision. Leave the LP paths crawlable so indexing services can see the directive. The main portfolio does not act as a Tabiji acquisition channel.

### Local verification

1. Run the normal build and site checks from the README. Run `node --test tests/analytics-consent.test.cjs tests/tabiji-signup.test.cjs` with Node.js 22 or later.
2. For a complete form preview, run `python3 scripts/build.py --tabiji-preview`. Use a temporary Wrangler config with `workers/tabiji-signup.mjs` as its entry point, `dist-cloudflare` as its assets, and `assets.run_worker_first = ["/api/tabiji/signup"]`. Configure a local D1 binding called `TABIJI_DB` with `migrations/tabiji` as its migration directory. Set `TABIJI_LOCAL_PREVIEW = "1"` and use a public [Turnstile test secret](https://developers.cloudflare.com/turnstile/troubleshooting/testing/). Apply the migration with `wrangler d1 migrations apply TABIJI_DB --local --config <local-config>`. Start `wrangler dev --local --ip 127.0.0.1 --config <local-config>` and use synthetic signups. The test config and its local data belong outside the repository. Use the same local persistence directory for both commands.
3. Before building release assets, remove preview mode. The normal build reads the production **public** sitekey from `data/tabiji.json`. Set it in the reviewed release commit so future builds reproduce the working form. Use the `TABIJI_TURNSTILE_SITE_KEY` override only for local candidate verification. The secret stays in the dedicated Worker's secret store. The build rejects a dummy sitekey supplied as a production value.

### Release and rollback

1. Confirm a delivered message to the public deletion address and that the Cloudflare account can add the Worker, D1 database, and Turnstile widget without enabling a paid plan. Record the current static Worker version and deployment IDs, the exact release commit, and the signup API route for rollback. Get explicit production approval before changing any resource.
2. Create the dedicated `tabiji-interest` D1 and a Turnstile widget restricted to `yutchiapps.com`. Apply `migrations/tabiji` to that database, put the real database ID and public sitekey in the reviewed release commit, and bind `TABIJI_TURNSTILE_SECRET` only to `yutchi-tabiji-signup`. Use only the dedicated database named in the Tabiji deployment config.
3. With the approved commit and real public sitekey, generate static assets and GitHub Pages redirects, rerun the checks, and dry-run both Worker configurations. Publish the signup Worker on `yutchiapps.com/api/tabiji/*`, then publish the static Worker with the LPs and let GitHub Pages publish the legacy redirects from `main`. The signup endpoint accepts JSON POST at `/api/tabiji/signup` and returns generic responses. For post-release verification use a synthetic address, verify the saved row and consenting GA4 flow, then remove the synthetic record and exclude that QA campaign from both GA4 metrics. Record the public LP launch time and the acquisition start time. Start the 14-day measurement window when planned acquisition starts.
4. To roll back, restore the recorded version of `yutchi-apps` and detach the dedicated signup route so it stops accepting submissions. Revert the Tabiji commit on `main` and let GitHub Pages regenerate from that revision. Retain existing D1 data for the authorized retention and deletion process. A Worker rollback leaves D1 contents independent. Keep the last reviewed deployment available until the rollout is verified.

### Registration data and deletion

`signups` holds lowercase, trimmed email, market, locale, optional route and step-app answers, three optional UTM labels, a UTC creation timestamp, and the contact consent/version. The key is `(email, market)`. A retry keeps the original record and returns the same public response. An email may count once in each market. The registration Worker has a write-only public HTTP interface. Access the database through authorized Cloudflare account access only.

- During the test, check both the Inbox and Junk folders for deletion and unsubscribe requests sent to the verified support address. The delivery test reached iCloud Junk. Check both folders during the retention period as well. Normalize the email as the Worker does and run `DELETE FROM signups WHERE email = ?` with a bound parameter through the authenticated [D1 query API](https://developers.cloudflare.com/api/resources/d1/subresources/database/methods/query/). Run `SELECT COUNT(*) FROM signups WHERE email = ?` with the same parameter to verify deletion across all markets. Use a private client and a secret prompt for inputs. Record only the result and time in routine logs.
- At the end of the 14-day test, keep aggregate counts and the decision date. If the app will not be built, delete the registration data within 30 days of that decision. If development proceeds, delete each registration after sending the launch email or receiving an unsubscribe, whichever happens first. Resolve the decision independently for each market where appropriate. Close registration at the end of the measurement window and verify the expected remaining row count. For a discarded market, use a bound market value with `DELETE FROM signups WHERE market = ?`. When the entire test is closed and no contacts remain to be notified, use `DELETE FROM signups` on the dedicated database after the operator confirms scope.
- Operational deletion removes live rows. D1 [Time Travel](https://developers.cloudflare.com/d1/reference/time-travel/) may still cover the time before a deletion until the platform recovery window expires. If a restore is required, keep intake closed until prior deletions are reapplied. Avoid exporting contact records to reporting files.
