# -*- coding: utf-8 -*-
"""Optional, fail-closed website measurement; no application metadata changes."""
import html
import json
import re
from pathlib import Path
from urllib.parse import parse_qs, urlsplit


def load_settings(root, products):
    settings = json.loads((root / 'data/measurement.json').read_text(encoding='utf-8'))
    token = settings.get('google_site_verification', '')
    if not isinstance(token, str) or (token and not re.fullmatch(r'[A-Za-z0-9_-]+', token)):
        raise ValueError('Invalid Google verification token; use the actual Google value.')
    analytics = settings.get('analytics', {})
    if type(analytics.get('enabled')) is not bool or type(analytics.get('account_settings_reviewed')) is not bool:
        raise ValueError('Analytics switches must be explicit booleans.')
    measurement_id = analytics.get('measurement_id', '')
    if not isinstance(measurement_id, str) or (measurement_id and (not re.fullmatch(r'G-[A-Z0-9]{10}', measurement_id) or measurement_id in ('G-XXXXXXXXXX', 'G-0000000000'))):
        raise ValueError('Use a real Measurement ID from the GA4 interface, or leave it empty.')
    if analytics.get('consent_version') != 1:
        raise ValueError('Consent version changes require a runtime and disclosure review.')
    if analytics['enabled'] and (not measurement_id or not analytics['account_settings_reviewed']):
        raise ValueError('Analytics stays disabled until a real ID and account settings review are available.')
    campaigns = settings.get('apple_campaign_links', {})
    known = {p['id']: p for p in products}
    if not isinstance(campaigns, dict) or not set(campaigns).issubset(known):
        raise ValueError('Campaigns must refer to existing released catalog products.')
    for product_id, regions in campaigns.items():
        if not isinstance(regions, dict) or not set(regions).issubset(known[product_id]['store_urls']):
            raise ValueError('Campaign region must have an existing verified store destination.')
        for region, entry in regions.items():
            if not isinstance(entry, dict) or entry.get('source') != 'App Store Connect' or not re.fullmatch(r'\d{4}-\d{2}-\d{2}', entry.get('verified_at', '')):
                raise ValueError('Campaign requires its real App Store Connect source and verification date.')
            target = urlsplit(entry.get('url', ''))
            original_id = re.search(r'/id(\d+)', known[product_id]['store_urls'][region]).group(1)
            params = parse_qs(target.query, keep_blank_values=True)
            if target.scheme != 'https' or target.netloc != 'apps.apple.com' or target.fragment or not re.search(r'/id' + original_id + r'$', target.path):
                raise ValueError('Campaign must preserve the verified App Store app ID.')
            if set(params) != {'pt', 'ct', 'mt'} or any(len(values) != 1 for values in params.values()):
                raise ValueError('Campaign requires exactly one real pt, ct, and mt parameter.')
            if not re.fullmatch(r'\d+', params['pt'][0]) or not re.fullmatch(r'[A-Za-z0-9_.-]{1,30}', params['ct'][0]) or params['mt'][0] not in ('8', '12'):
                raise ValueError('Campaign values require review; do not guess or silently rewrite them.')
    return settings


def campaign_url(settings, product, region):
    return settings['apple_campaign_links'].get(product['id'], {}).get(region, {}).get('url', product['store_urls'][region])


def measurement_head(settings, lang, canonical, title, body, products, *, tabiji=False):
    # Only fixed generated values enter this config; visitor URL/query data never does.
    catalog_urls = {campaign_url(settings, p, region) for p in products for region in p['store_urls']}
    body_links = {html.unescape(href) for href in re.findall(r'\bhref="([^"]+)"', body)}
    approved = sorted(catalog_urls & body_links)
    config = dict(settings['analytics'], canonical_url=canonical, page_title=title, language=lang,
                  allowed_hashes=sorted({'main', *re.findall(r'\bid="([^"]+)"', body)}),
                  app_store_urls=approved)
    if tabiji:
        config['tabiji_market'] = lang
        config['allowed_hashes'].append('tabiji-analytics-privacy')
    encoded = json.dumps(config, ensure_ascii=False).replace('<', '\\u003c').replace('>', '\\u003e').replace('&', '\\u0026')
    return '<meta name="referrer" content="origin"><script id="site-measurement-config" type="application/json">' + encoded + '</script><script src="/analytics.js" defer></script>'


def settings_button(lang):
    label = '解析の同意設定を変更' if lang == 'ja' else 'Analytics preferences'
    return '<button type="button" class="analytics-settings" data-analytics-settings hidden>' + label + '</button>'


def privacy_notice(lang):
    return (Path(__file__).resolve().parents[1] / 'data' / f'cloudflare-website-privacy.{lang}.html').read_text()
