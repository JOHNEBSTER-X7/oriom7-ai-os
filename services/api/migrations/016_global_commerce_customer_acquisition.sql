-- GCAOS V1.5: buyer account activity and commercial sales intelligence.
CREATE TABLE IF NOT EXISTS commerce_account_activities (
 activity_id UUID PRIMARY KEY DEFAULT gen_random_uuid(), owner_subject TEXT NOT NULL,
 prospect_id UUID NOT NULL REFERENCES commerce_prospects(prospect_id) ON DELETE CASCADE,
 opportunity_id UUID REFERENCES commerce_opportunities(opportunity_id) ON DELETE SET NULL,
 activity_type TEXT NOT NULL CHECK(activity_type IN ('research_note','call','meeting','email_manual','event','referral','proposal','other')),
 subject TEXT NOT NULL CHECK(length(subject) BETWEEN 3 AND 240),
 notes TEXT NOT NULL CHECK(length(notes) BETWEEN 5 AND 4000),
 occurred_at TIMESTAMPTZ NOT NULL DEFAULT NOW(), next_action TEXT NOT NULL DEFAULT '',
 next_action_due TIMESTAMPTZ, created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS commerce_account_activity_idx ON commerce_account_activities(owner_subject,prospect_id,occurred_at DESC);
CREATE INDEX IF NOT EXISTS commerce_account_activity_due_idx ON commerce_account_activities(owner_subject,next_action_due) WHERE next_action_due IS NOT NULL;
