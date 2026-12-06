# Google Search Console setup

Use the production site for ownership and indexing checks.

## Property and ownership

1. Sign in to [Search Console](https://search.google.com/search-console/) with the Google account intended to retain ownership. Check for an existing property before adding one.
2. Choose the existing property for `https://yutchiapps.com/` if available. Otherwise, add that exact URL-prefix property, or use a Domain property if you can verify DNS ownership.
3. Follow the ownership method selected by the account owner. Verify that any required file or DNS record matches the value Google supplies before selecting **Verify**. The legacy GitHub Pages token belongs to the old property.

## Sitemap and indexing

In the verified property's **Sitemaps** report, submit:

`https://yutchiapps.com/sitemap.xml`

Confirm processing in Search Console. The production `robots.txt` also points to this sitemap. See [Google’s sitemap instructions](https://developers.google.com/search/docs/crawling-indexing/sitemaps/build-sitemap).

Use **URL Inspection** for the home page and `/en/apps/file-transfer-preflight/`. Compare the indexed status and Google-selected canonical with the intended URL. Use a live test to diagnose access; request indexing if appropriate. An accessible page or successful live test does not guarantee indexing. [URL Inspection documentation](https://support.google.com/webmasters/answer/9012289?hl=en).

## Measurement baseline

Export an initial Performance report when data is available. Compare matching date ranges using Pages and Queries, separating the English File Transfer page from the whole site. Record impressions, clicks, CTR, and average position. These measure Google Search exposure and visits to this website; they do not measure App Store purchases or website-to-store clicks. [Performance report](https://support.google.com/webmasters/answer/7576553?hl=en).

The sibling support projects are outside this URL prefix. Add their own URL-prefix properties only if separate search diagnostics are needed; preserve their existing URLs.
