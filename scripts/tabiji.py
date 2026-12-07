"""Render the independent Tabiji demand test."""
from html import escape
from measurement import measurement_head


TABIJI_PATHS = {'ja': 'tabiji/', 'es': 'es/tabiji/', 'en': 'en/tabiji/'}
TABIJI_CONSENT = 'tabiji-contact-v1'
LANGUAGE_NAMES = {'ja': '日本語', 'es': 'Español', 'en': 'English'}
OG_LOCALES = {'ja': 'ja_JP', 'es': 'es_ES', 'en': 'en_US'}


def render_tabiji(lang, copy, base, contact, site_key, settings, products):
    c = {key: escape(value) for key, value in copy.items()}
    canonical = base + '/' + TABIJI_PATHS[lang]
    title = f'{copy["headline"]} | Tabiji'
    alternates = ''.join(
        f'<link rel="alternate" hreflang="{code}" href="{base}/{path}">'
        for code, path in (*TABIJI_PATHS.items(), ('x-default', TABIJI_PATHS['ja']))
    )
    og_alternates = ''.join(
        f'<meta property="og:locale:alternate" content="{locale}">'
        for code, locale in OG_LOCALES.items() if code != lang
    )
    language_links = []
    for code, path in TABIJI_PATHS.items():
        current = ' aria-current="page"' if code == lang else ''
        language_links.append(f'<a href="/{path}" lang="{code}" hreflang="{code}"{current}>{LANGUAGE_NAMES[code]}</a>')
    languages = ''.join(language_links)

    route_order = ('tokaido', 'camino') if lang == 'ja' else ('camino', 'tokaido')
    routes = ''.join(
        f'<li><strong>{c[route]}</strong><span>{c[route + "_distance"]}</span></li>'
        for route in route_order
    )
    options = ''.join(f'<option value="{route}">{c[route]}</option>' for route in (*route_order, 'both'))
    body = f'''
<section class="tabiji-hero" aria-labelledby="tabiji-title">
  <p class="tabiji-wordmark">Tabiji</p>
  <h1 id="tabiji-title">{c['headline']}</h1>
  <p class="tabiji-description">{c['description']}</p>
  <p>{c['concept']}</p>
  <button type="button" class="tabiji-button" data-tabiji-cta aria-expanded="false" aria-controls="tabiji-form" hidden>{c['cta']}</button>
  <noscript><p>{c['javascript']}</p></noscript>
  <form class="tabiji-form" id="tabiji-form" action="/api/tabiji/signup" method="post" aria-labelledby="tabiji-signup"
        data-site-key="{escape(site_key)}" data-consent-version="{TABIJI_CONSENT}" hidden>
    <h2 id="tabiji-signup" tabindex="-1">{c['signup']}</h2>
    <label for="tabiji-email">{c['email']}</label>
    <input id="tabiji-email" name="email" type="email" autocomplete="email" maxlength="254" required>
    <label for="tabiji-route">{c['preferred_route']}</label>
    <select id="tabiji-route" name="route"><option value="">{c['choose_route']}</option>{options}</select>
    <label for="tabiji-step-app">{c['step_app']}</label>
    <select id="tabiji-step-app" name="step_app"><option value="">{c['unanswered']}</option><option value="yes">{c['yes']}</option><option value="no">{c['no']}</option></select>
    <label class="tabiji-consent"><input type="checkbox" name="consent" required aria-describedby="tabiji-privacy-use tabiji-retention"><span>{c['consent']}</span></label>
    <section class="tabiji-privacy" id="tabiji-signup-privacy" aria-labelledby="tabiji-privacy-title">
      <h3 id="tabiji-privacy-title">{c['privacy_heading']}</h3>
      <p id="tabiji-privacy-use">{c['privacy_use']}</p>
      <p id="tabiji-retention">{c['privacy_retention']}</p>
      <p>{c['privacy_contact']}: <a href="mailto:{escape(contact)}">{escape(contact)}</a></p>
      <p>{c['privacy_bot']} <a href="https://www.cloudflare.com/privacypolicy/">{c['cloudflare_policy']}</a></p>
    </section>
    <div id="tabiji-challenge"></div>
    <p class="tabiji-status" id="tabiji-status" role="status" aria-live="polite"
       data-pending="{c['pending']}" data-failure="{c['failure']}" data-challenge="{c['challenge']}" data-unavailable="{c['unavailable']}"></p>
    <button class="tabiji-button" type="submit" disabled>{c['submit']}</button>
  </form>
  <p class="tabiji-status" id="tabiji-success" role="status" tabindex="-1" hidden>{c['success']}</p>
</section>
<section class="tabiji-section" aria-labelledby="tabiji-routes-title">
  <h2 id="tabiji-routes-title">{c['route_heading']}</h2>
  <ul class="tabiji-routes">{routes}</ul>
</section>
<section class="tabiji-section" aria-labelledby="tabiji-plans-title">
  <h2 id="tabiji-plans-title">{c['plans']}</h2>
  <dl class="tabiji-plans"><div><dt>{c['free']}</dt><dd>{c['free_details']}</dd></div><div><dt>{c['pro']}</dt><dd>{c['pro_details']}</dd></div></dl>
</section>'''
    measurement = measurement_head(settings, lang, canonical, title, body, products, tabiji=True)
    return f'''<!doctype html>
<html lang="{lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{escape(title)}</title><meta name="description" content="{c['description']}"><meta name="robots" content="noindex">
<link rel="canonical" href="{canonical}">{alternates}
<meta property="og:type" content="website"><meta property="og:site_name" content="Yutchi Apps">
<meta property="og:title" content="{escape(title)}"><meta property="og:description" content="{c['description']}">
<meta property="og:url" content="{canonical}"><meta property="og:image" content="{base}/assets/yutchi-developer-avatar.png">
<meta property="og:locale" content="{OG_LOCALES[lang]}">{og_alternates}<meta name="twitter:card" content="summary">
{measurement}<link rel="icon" href="/assets/yutchi-developer-avatar.png"><link rel="stylesheet" href="/styles.css"><script src="/tabiji.js" defer></script>
</head><body class="tabiji-page">
<a class="skip-link" href="#main">{c['skip']}</a>
<header class="tabiji-header"><a href="/{'en/' if lang != 'ja' else ''}">Yutchi Apps</a><nav aria-label="{c['language_nav']}">{languages}</nav></header>
<main id="main" class="tabiji-main">{body}</main>
<footer class="tabiji-footer" id="tabiji-analytics-privacy">
  <h2>{c['analytics_privacy']}</h2><p>{c['analytics_details']}</p>
  <p>{c['analytics_choice']} <a href="https://policies.google.com/privacy">{c['google_policy']}</a></p>
  <button type="button" class="analytics-settings" data-analytics-settings hidden>{c['analytics_settings']}</button>
</footer></body></html>
'''
