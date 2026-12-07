-- GCAOS V1.6: route lanes, logistics providers, freight quotes, trade drafts and readiness.
CREATE TABLE IF NOT EXISTS commerce_trade_routes (
 route_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
 owner_subject TEXT NOT NULL,
 origin_country CHAR(2) NOT NULL REFERENCES commerce_country_desks(country_code),
 origin_node TEXT NOT NULL CHECK(length(origin_node) BETWEEN 2 AND 180),
 origin_node_type TEXT NOT NULL CHECK(origin_node_type IN ('port','airport','rail_terminal','city','warehouse','other')),
 destination_country CHAR(2) NOT NULL REFERENCES commerce_country_desks(country_code),
 destination_node TEXT NOT NULL CHECK(length(destination_node) BETWEEN 2 AND 180),
 destination_node_type TEXT NOT NULL CHECK(destination_node_type IN ('port','airport','rail_terminal','city','warehouse','other')),
 transport_mode TEXT NOT NULL CHECK(transport_mode IN ('ocean','air','rail','road','multimodal')),
 service_provider_id UUID REFERENCES commerce_prospects(prospect_id) ON DELETE SET NULL,
 service_name TEXT NOT NULL DEFAULT '',
 estimated_transit_days INTEGER CHECK(estimated_transit_days IS NULL OR estimated_transit_days BETWEEN 1 AND 365),
 source_url TEXT NOT NULL DEFAULT '',
 notes TEXT NOT NULL DEFAULT '',
 created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
 CHECK(origin_country <> destination_country OR origin_node <> destination_node)
);
CREATE INDEX IF NOT EXISTS commerce_trade_routes_owner_idx ON commerce_trade_routes(owner_subject,created_at DESC);
CREATE INDEX IF NOT EXISTS commerce_trade_routes_lane_idx ON commerce_trade_routes(owner_subject,origin_country,destination_country,transport_mode);

CREATE TABLE IF NOT EXISTS commerce_freight_quotes (
 freight_quote_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
 owner_subject TEXT NOT NULL,
 route_id UUID NOT NULL REFERENCES commerce_trade_routes(route_id) ON DELETE CASCADE,
 provider_prospect_id UUID REFERENCES commerce_prospects(prospect_id) ON DELETE SET NULL,
 provider_name TEXT NOT NULL CHECK(length(provider_name) BETWEEN 2 AND 240),
 currency CHAR(3) NOT NULL,
 base_freight NUMERIC(18,2) NOT NULL CHECK(base_freight >= 0),
 surcharges NUMERIC(18,2) NOT NULL DEFAULT 0 CHECK(surcharges >= 0),
 insurance NUMERIC(18,2) NOT NULL DEFAULT 0 CHECK(insurance >= 0),
 handling NUMERIC(18,2) NOT NULL DEFAULT 0 CHECK(handling >= 0),
 transit_days INTEGER CHECK(transit_days IS NULL OR transit_days BETWEEN 1 AND 365),
 incoterm TEXT NOT NULL DEFAULT '',
 valid_until TIMESTAMPTZ,
 source_url TEXT NOT NULL DEFAULT '',
 notes TEXT NOT NULL DEFAULT '',
 created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS commerce_freight_quote_route_idx ON commerce_freight_quotes(owner_subject,route_id,created_at DESC);

CREATE TABLE IF NOT EXISTS commerce_trade_cases (
 trade_case_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
 owner_subject TEXT NOT NULL,
 name TEXT NOT NULL CHECK(length(name) BETWEEN 3 AND 240),
 opportunity_id UUID REFERENCES commerce_opportunities(opportunity_id) ON DELETE SET NULL,
 supplier_quote_id UUID REFERENCES commerce_supplier_quotes(quote_id) ON DELETE SET NULL,
 freight_quote_id UUID REFERENCES commerce_freight_quotes(freight_quote_id) ON DELETE SET NULL,
 route_id UUID REFERENCES commerce_trade_routes(route_id) ON DELETE SET NULL,
 status TEXT NOT NULL DEFAULT 'preparation' CHECK(status IN ('preparation','ready_for_human_review','blocked','closed')),
 notes TEXT NOT NULL DEFAULT '',
 created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
 updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS commerce_trade_case_owner_idx ON commerce_trade_cases(owner_subject,updated_at DESC);

CREATE TABLE IF NOT EXISTS commerce_trade_documents (
 trade_document_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
 owner_subject TEXT NOT NULL,
 trade_case_id UUID NOT NULL REFERENCES commerce_trade_cases(trade_case_id) ON DELETE CASCADE,
 document_type TEXT NOT NULL CHECK(document_type IN ('pro_forma_invoice','commercial_invoice_draft','packing_list','purchase_order_draft','shipping_instructions')),
 reference TEXT NOT NULL DEFAULT '',
 issue_date DATE,
 seller_name TEXT NOT NULL CHECK(length(seller_name) BETWEEN 2 AND 240),
 buyer_name TEXT NOT NULL CHECK(length(buyer_name) BETWEEN 2 AND 240),
 seller_prospect_id UUID REFERENCES commerce_prospects(prospect_id) ON DELETE SET NULL,
 buyer_prospect_id UUID REFERENCES commerce_prospects(prospect_id) ON DELETE SET NULL,
 currency CHAR(3) NOT NULL,
 origin_country CHAR(2) NOT NULL REFERENCES commerce_country_desks(country_code),
 destination_country CHAR(2) NOT NULL REFERENCES commerce_country_desks(country_code),
 incoterm TEXT NOT NULL DEFAULT '',
 delivery_location TEXT NOT NULL DEFAULT '',
 line_items JSONB NOT NULL CHECK(jsonb_typeof(line_items)='array'),
 notes TEXT NOT NULL DEFAULT '',
 state TEXT NOT NULL DEFAULT 'draft' CHECK(state IN ('draft','reviewed','rejected')),
 created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS commerce_trade_document_case_idx ON commerce_trade_documents(owner_subject,trade_case_id,created_at DESC);

CREATE TABLE IF NOT EXISTS commerce_trade_readiness_checks (
 check_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
 owner_subject TEXT NOT NULL,
 trade_case_id UUID NOT NULL REFERENCES commerce_trade_cases(trade_case_id) ON DELETE CASCADE,
 check_key TEXT NOT NULL CHECK(check_key IN (
  'hs_classification_review','export_controls_review','sanctions_review','country_of_origin_review',
  'product_compliance_review','licence_requirements_review','import_duties_and_taxes_review',
  'incoterm_review','insurance_review','logistics_quote_review','document_consistency_review','human_approval'
 )),
 status TEXT NOT NULL DEFAULT 'pending' CHECK(status IN ('pending','complete','not_applicable','needs_review')),
 rationale TEXT NOT NULL DEFAULT '',
 reviewed_by TEXT,
 updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
 UNIQUE(owner_subject,trade_case_id,check_key)
);
CREATE INDEX IF NOT EXISTS commerce_trade_checks_case_idx ON commerce_trade_readiness_checks(owner_subject,trade_case_id,status);
