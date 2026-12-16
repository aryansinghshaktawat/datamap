-- Synthetic schema for the datamap fixture. Awkward on purpose:
-- quoted identifiers, a schema prefix, CHECKs with commas, table-level keys, both comment styles.

CREATE TABLE users (
    id              BIGSERIAL PRIMARY KEY,
    full_name       VARCHAR(120) NOT NULL,
    email           VARCHAR(255) UNIQUE,
    contact_no      VARCHAR(20),                  /* a phone number, though the name doesn't say so */
    dob             DATE,
    address_line    TEXT,
    city            VARCHAR(80),
    pincode         CHAR(6),
    pan_no          CHAR(10),
    aadhaar_no      VARCHAR(14),
    password_hash   TEXT NOT NULL,
    referral_code   VARCHAR(12),                  -- no sample column for this one
    status          VARCHAR(16) NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'blocked', 'deleted')),
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at      TIMESTAMPTZ
);

CREATE TABLE IF NOT EXISTS public.orders (
    id            BIGSERIAL,
    user_id       BIGINT REFERENCES users (id) ON DELETE SET NULL,
    order_total   NUMERIC(10, 2) NOT NULL,
    currency      CHAR(3) NOT NULL DEFAULT 'INR',
    stock_qty     INTEGER NOT NULL DEFAULT 0,
    status        VARCHAR(16) NOT NULL,
    created_at    TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT now(),
    updated_at    TIMESTAMP WITH TIME ZONE,
    PRIMARY KEY (id),
    CONSTRAINT orders_total_positive CHECK (order_total >= 0)
);

CREATE TABLE payments (
    id             BIGSERIAL PRIMARY KEY,
    order_id       BIGINT NOT NULL REFERENCES orders (id),
    card_number    VARCHAR(23),                   -- legacy: stored before tokenisation
    amount         NUMERIC(10,2) NOT NULL,
    currency       CHAR(3) NOT NULL,
    billing_gstin  CHAR(15),
    status         VARCHAR(16) NOT NULL,
    created_at     TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE support_tickets (
    id          BIGSERIAL PRIMARY KEY,
    user_id     BIGINT REFERENCES users (id),
    subject     VARCHAR(200),
    remarks     TEXT,
    status      VARCHAR(16) NOT NULL DEFAULT 'open',
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at  TIMESTAMPTZ
);

CREATE TABLE event_attendees (
    id              BIGSERIAL PRIMARY KEY,
    event_code      VARCHAR(20) NOT NULL,
    attendee_name   VARCHAR(120) NOT NULL,
    attendee_dob    DATE,
    guardian_email  VARCHAR(255),
    city            VARCHAR(80),
    medical_notes   TEXT,                         -- allergies, mobility needs
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE audit_log (
    id             BIGSERIAL PRIMARY KEY,
    actor_user_id  BIGINT,
    "Action"       VARCHAR(40) NOT NULL,
    ip_address     INET,
    details        JSONB,
    created_at     TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX idx_orders_user ON public.orders (user_id);
