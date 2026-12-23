-- ORIOM7 prompt marketplace listings and purchase ledger.
CREATE TABLE IF NOT EXISTS oriom7_marketplace_listings (
 listing_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
 creator_subject TEXT NOT NULL,
 title TEXT NOT NULL,
 description TEXT NOT NULL,
 prompt_content TEXT NOT NULL,
 category TEXT NOT NULL,
 tags JSONB NOT NULL DEFAULT '[]'::jsonb,
 price_currency CHAR(3) NOT NULL DEFAULT 'usd',
 price_minor BIGINT NOT NULL CHECK(price_minor>=0),
 stripe_price_id TEXT,
 access_type TEXT NOT NULL CHECK(access_type IN ('free','one_time','subscription')),
 status TEXT NOT NULL DEFAULT 'draft' CHECK(status IN ('draft','published','rejected')),
 review_note TEXT NOT NULL DEFAULT '',
 created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
 updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS oriom7_marketplace_browse_idx
 ON oriom7_marketplace_listings(status,category,created_at DESC);
CREATE INDEX IF NOT EXISTS oriom7_marketplace_creator_idx
 ON oriom7_marketplace_listings(creator_subject,created_at DESC);
CREATE TABLE IF NOT EXISTS oriom7_marketplace_orders (
 order_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
 stripe_session_id TEXT NOT NULL UNIQUE,
 listing_id UUID NOT NULL REFERENCES oriom7_marketplace_listings(listing_id),
 buyer_subject TEXT NOT NULL,
 status TEXT NOT NULL DEFAULT 'pending' CHECK(status IN ('pending','paid','refunded','failed')),
 currency CHAR(3) NOT NULL,
 amount_minor BIGINT NOT NULL CHECK(amount_minor>=0),
 stripe_payment_intent TEXT,
 created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
 updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS oriom7_marketplace_buyer_idx
 ON oriom7_marketplace_orders(buyer_subject,status,created_at DESC);
