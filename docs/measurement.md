# Website measurement operations

Prepared 2026-10-27. The owner approved production deployment and consent-gated activation on 2026-10-28. Live validation results are recorded separately; this approval alone is not proof of delivery. `data/measurement.json` is the only configuration source. Analytics requires an explicit enabled switch and visitor opt-in; IDs must come from the actual administration interface, never examples.

## Production origin and consent

The web stream is **Yutchi Apps Website**, measurement ID **`G-74EBNQ9ZC0`**. The production site is `https://yutchiapps.com/`. The legacy GitHub Pages documents redirect to the production paths without loading the Google tag. The 2026-10-28 GitHub Pages measurements are retained as [historical verification evidence](ga4-verification.json).

Use GA4 Admin → Data streams → Yutchi Apps Website → edit stream details. Set the website URL to `https://yutchiapps.com` and retain the measurement ID. After the Worker is deployed, open a fresh browser session, visit the public site and select **同意する**. In Realtime, examine the `page_view` and confirm the production hostname where shown. If it is absent, use DevTools → Network, filter for `g/collect`, and check for a successful response with `tid=G-74EBNQ9ZC0` and `dl` set to a `https://yutchiapps.com/` URL. Regional Google Analytics collection hosts also use this endpoint path. Check the stream ID, blockers and property filters if the request succeeds but Realtime stays empty.

For campaign verification, visit `https://yutchiapps.com/?utm_source=qa&utm_medium=email&utm_campaign=domain_migration` after choosing consent. The `dl` parameter should contain those campaign fields. Use synthetic, non-personal labels. A URL containing another query parameter should produce no tag or collection request. For repeatable browser checks, the candidate runner uses the real Google tag with collection intercepted locally, and requires Playwright and Google Chrome:

```sh
python3 scripts/build.py --legacy-redirects
GA4_EVIDENCE_DIR=/tmp/yutchi-ga4-candidate node tests/analytics-browser.cjs
```

The runner's `production` mode is for an approved live test and sends real measurement requests. GA4 Realtime reception is checked separately in the property.

## GA4 account prerequisites

Reuse a matching property if one already exists. Otherwise prepare account/property **Yutchi Apps**, web stream **Yutchi Apps Website**, and `https://yutchiapps.com`. Use Japan reporting time and JPY reporting currency; these do not change App Store prices. The owner must review Google's actual terms and data processing agreement before accepting them.

Before setting `account_settings_reviewed` to true, inspect the real administration interface and record:

- The actual `G-` Measurement ID from the web stream; no example or invented IDs.
- Optional account data sharing OFF; no Ads/product advertising links, Google Signals, user-provided data collection, advertising personalization, or remarketing activation.
- **All Enhanced Measurement OFF**, including outbound clicks and history-based pageviews. This prevents duplicate click events and uncontrolled link/query collection. Automatic base GA4 events may still exist.
- Email/query data redaction enabled as a supplementary safeguard; it is not the site's primary privacy boundary.
- User/event retention at the shortest suitable offered period (normally two months), activity-based retention reset OFF, and unnecessary granular location/device collection OFF. Retention settings do not delete every standard aggregate report on that schedule.
- Record the owner's decision on the separate data-processing terms. The owner must review and accept any contract personally; do not infer this from acceptance of the general GA terms.

Then enter the real ID, keeping `enabled:false` until approval and validation. Account creation, settings review, a saved configuration, and live collection are separate completion states. See [Google privacy controls](https://developers.google.com/tag-platform/security/guides/privacy), [consent](https://developers.google.com/tag-platform/security/guides/consent), and [data redaction](https://support.google.com/analytics/answer/13544947?hl=en).

## Consent and payload boundaries

The local `analytics.js` creates a compact Japanese/English Accept/Reject panel only when configuration and origin are valid. Google code is absent until opt-in; rejected, missing, expired, invalid, or unavailable preferences do not load it. Only the scoped choice/version/expiry is saved in localStorage, for up to 180 days. The footer reopens settings. Withdrawal disables collection before clearing this integration's host-only `yutchi_apps_ga` cookies at `/` and reloading without the Google tag. Cross-tab withdrawal is handled. Previously sent or already-started requests cannot be recalled.

The Google tag is restricted to the production origin and generated pathname. The page location uses the canonical production URL and approved campaign parameters (`utm_source`, `utm_medium`, `utm_campaign`, `utm_term`, `utm_content`, `utm_id`, `utm_source_platform`). Unknown query keys, duplicate parameters, invalid campaign labels and undeclared fragments disable measurement. Approved fragments stay out of the payload. The page title is generated and the referrer is reduced to its origin. The site sends an origin-only HTTP Referrer header; the tag loader requests no referrer. Advertising consent stays denied, ad data redaction is enabled, and URL passthrough is disabled. No email, link text, user ID, application content, or arbitrary URL is supplied by this integration.

Google still processes network/browser/device information and analytics identifiers after consent. Do not describe GA4 as completely anonymous or as sending no IP address. Website-specific disclosure is generated in Japanese and English at `/privacy-policies/#website-privacy`. Application policies and application behavior remain distinct and unchanged. Applicable regional obligations and international processing arrangements require the owner's review; this implementation is not legal certification.

## App Store clicks and Apple campaign links

Enhanced Measurement's general outbound collector exposes fields such as `link_url`; page-location overrides do not sanitize every other field. To meet the stricter scope here, it stays OFF. A small fallback emits the standard event name `click` with only `link_url`, `link_domain:'apps.apple.com'`, and `outbound:true`, after consent and tag initialization. The URL must exactly match a verified link rendered on that page, belong to a released product, and have no unapproved parameters. Other links, mail links, arbitrary query values, and internal navigation receive no custom events. See Google's [outbound collection](https://support.google.com/analytics/answer/13566436?hl=en).

In GA4, filter `click` by `link_domain=apps.apple.com` and `outbound=true`; use page location, link URL, event count, and available source/medium. Treat this as a store-visit proxy, never a download or sale. Do not enable an automatic outbound collector alongside this fallback.

Apple campaign links remain optional. Add only links actually generated in App Store Connect, using the requested campaign name `yutchi_apps_website` where available. Entries under `apple_campaign_links` are keyed by catalog product ID and existing `jp`/`us` region, with `url`, `source:"App Store Connect"`, and `verified_at:"YYYY-MM-DD"`. Preserve real app IDs and `pt`/`ct`/`mt`; no guessed tokens. Empty mappings preserve working untagged links. Campaigns affect CTA links only; structured data retains the original store destination. Apple reports downstream acquisition under its eligibility/privacy conditions; unavailable figures are not zero. [Apple documentation](https://developer.apple.com/help/app-store-connect-analytics/acquisition/campaign-links/).

## Validation, deployment, and rollback

Run:

```sh
python3 scripts/build.py --legacy-redirects
python3 scripts/check_site.py
python3 scripts/check_cloudflare.py
node --test tests/analytics-consent.test.cjs
git diff --check
```

The Node tests use offline mocks and do not prove Google Realtime delivery. Before enabling production analytics, review the real settings and consent/privacy obligations, then obtain explicit deployment approval. After approved deployment, validate network requests and cookies in both languages: fresh visit/reject sends no Google requests; accept produces one initial pageview; an approved App Store click produces one click; reject/withdraw/cross-tab revoke stops future collection. Inspect actual payloads for query/email/path leakage and confirm Realtime only after consent. Do not use private sample data. Record the browser result and the property’s Realtime result separately. Disable collection if verification finds unintended data transmission.

For rollback, set `enabled:false`, rebuild, review, and deploy through the approved procedure. Keep the existing URLs. Removing the Google integration entirely also requires removing generated runtime/config/settings entries and revising only the website notice; do not alter app policies or binaries.

## Meta

No Meta Pixel, ad account, retargeting audience, or Conversions API is installed. Existing Open Graph title/description/image metadata is for sharing previews. A future advertising proposal would need separate approval, consent/privacy review, actual payload tests, and a way to disable it; Open Graph metadata does not activate advertising.

## Tabiji 14-day demand test

The three Tabiji LP paths share the existing consent control. A prior rejection applies on these pages. A prior acceptance from before the Tabiji disclosure requires a new opt-in on the LP before its custom events can be sent. After an opt-in, the analytics runtime sends one `tabiji_lp_view` per page load, and at most one `tabiji_cta_click` and one `tabiji_form_submit` per page load. Success means the server accepted the registration request. Turnstile, validation and storage errors produce no successful-submit event.

The only custom parameters are `market`, `locale`, `route`, `utm_source`, `utm_medium`, and `utm_campaign`. Market represents the localized LP cohort (`ja`, `es`, or `en`). Route is attached only to the accepted registration event. Campaign labels use 1–64 ASCII characters, start with a letter or digit, and allow letters, digits, dots, underscores, hyphens, and tildes. Tabiji requires one value per allowed key. An unknown, malformed, or duplicate query key disables its analytics. The page-location field uses the canonical URL and UTM labels go in the custom event parameters.

After production approval, check or register the needed event-scoped custom dimensions in GA4 before opening the test. Verify the three events and their parameters in Realtime or DebugView. Use a synthetic campaign and exclude it from the 14-day report.

Record the public LP launch time and the acquisition start time separately, with time zone. Start the 14-day measurement window when verified LPs begin receiving planned acquisition traffic. If acquisition is ready at launch, these times can coincide. Use the same interval for every market and align the GA4 property time zone with the D1 UTC timestamps.

| Metric | Source and threshold |
| --- | --- |
| Acquisition | GA4 Total users for `tabiji_lp_view`, target at least 300 per market |
| Signup rate | GA4 Total users for `tabiji_form_submit` divided by GA4 Total users for `tabiji_lp_view`, target at least 5% per market |
| Deduplicated registrations | D1 rows in the period, target at least 15 per market, reported independently |
| CTA click rate | GA4 Total users for `tabiji_cta_click` divided by GA4 Total users for `tabiji_lp_view`, contextual |
| Route preferences | D1 counts by route and market for the same period |

The two GA4 signup-rate components come from consented traffic. GA4 acquisition may undercount actual visitors because of consent, blocking, or malformed campaign links. The GA4 signup event is an accepted request. Use Total users to avoid counting repeat events from the same GA4 user. D1 separately deduplicates on normalized email and market. Never use D1 totals as the numerator of the GA4 rate. If acquisition falls below the threshold during the measurement window, mark acquisition as unestablished. Time before planned acquisition starts provides no evidence of low demand. If only one market meets the criteria, report its MVP case on its own.
