from app.main import app


def test_openapi_contains_required_groups() -> None:
    paths = app.openapi()["paths"]
    required = {
        "/api/v1/auth/login",
        "/api/v1/users",
        "/api/v1/mandals",
        "/api/v1/gis/import",
        "/api/v1/works",
        "/api/v1/finance/bills",
        "/api/v1/finance/payments",
        "/api/v1/inspections",
        "/api/v1/inspections/sync",
        "/api/v1/ai/compare",
        "/api/v1/reviews",
        "/api/v1/notifications",
        "/api/v1/assistant/session",
    }
    assert required.issubset(paths)


def test_openapi_no_unexpected_public_secret_fields() -> None:
    schema = app.openapi()
    text = str(schema)
    assert "GEMINI_API_KEY" not in text
    assert "JWT_SECRET_KEY" not in text
