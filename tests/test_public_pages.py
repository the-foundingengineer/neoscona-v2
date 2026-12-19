from app import app, PUBLIC_PAGES


def test_corporate_pages_render_truthful_distinct_content():
    client = app.test_client()
    assert client.get("/").status_code == 200
    for slug, content in PUBLIC_PAGES.items():
        response = client.get(content["path"])
        assert response.status_code == 200
        assert content["title"].encode() in response.data
        assert content["status"].encode() in response.data
        assert b'aria-label="Main navigation"' in response.data
    maritime = client.get("/maritime").data
    assert b"not production approved" in maritime
    assert b"Vessel-specific procedures" in maritime
    automation = client.get("/automation").data
    assert b"Concepts under review" in automation
    contact = client.get("/contact").data
    assert b"mailto:hello@neoscona.xyz" in contact


def test_unknown_public_page_is_not_a_successful_generic_page():
    response = app.test_client().get("/not-a-page")
    assert response.status_code == 404
