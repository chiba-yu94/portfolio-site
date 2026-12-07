CREATE TABLE signups (
    email TEXT NOT NULL CHECK (length(email) BETWEEN 3 AND 254),
    market TEXT NOT NULL CHECK (market IN ('ja', 'es', 'en')),
    locale TEXT NOT NULL CHECK (locale = market),
    route TEXT CHECK (route IN ('tokaido', 'camino', 'both')),
    step_app TEXT CHECK (step_app IN ('yes', 'no')),
    utm_source TEXT CHECK (length(utm_source) BETWEEN 1 AND 64),
    utm_medium TEXT CHECK (length(utm_medium) BETWEEN 1 AND 64),
    utm_campaign TEXT CHECK (length(utm_campaign) BETWEEN 1 AND 64),
    created_at TEXT NOT NULL,
    contact_consent INTEGER NOT NULL CHECK (contact_consent = 1),
    consent_version TEXT NOT NULL,
    PRIMARY KEY (email, market)
) WITHOUT ROWID;
