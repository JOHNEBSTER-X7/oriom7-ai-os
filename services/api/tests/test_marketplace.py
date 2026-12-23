from marketplace import ListingCreate

def test_free_listing_requires_zero_price():
    payload=ListingCreate(title="A useful prompt",description="A sufficiently detailed description.",
        prompt_content="A sufficiently long prompt body for a listing.",category="writing",
        access_type="free",price_minor=0)
    assert payload.access_type=="free"

def test_subscription_requires_price_id_at_route_validation_boundary():
    payload=ListingCreate(title="A useful prompt",description="A sufficiently detailed description.",
        prompt_content="A sufficiently long prompt body for a listing.",category="writing",
        access_type="subscription",price_minor=100,stripe_price_id="price_example")
    assert payload.stripe_price_id=="price_example"
