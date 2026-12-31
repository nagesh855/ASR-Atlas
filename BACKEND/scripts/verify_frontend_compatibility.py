from pathlib import Path
import json

from app.main import app


FRONTEND_CONTRACT = Path(
    r"C:\Users\pedha\Desktop\asr-atlas-frontend\docs\API_CONTRACT.md"
)


def main() -> None:
    openapi = app.openapi()
    paths = set(openapi["paths"])
    required = {
        "/api/v1/auth/login",
        "/api/v1/auth/me",
        "/api/v1/works",
        "/api/v1/inspections",
        "/api/v1/inspections/sync",
        "/api/v1/ai/compare",
        "/api/v1/reviews",
    }
    missing = required - paths
    if missing:
        raise SystemExit("Backend OpenAPI missing required paths: " + ", ".join(sorted(missing)))
    if not FRONTEND_CONTRACT.exists():
        raise SystemExit("Frontend API contract not found")
    text = FRONTEND_CONTRACT.read_text(encoding="utf-8")
    if "Not confirmed" not in text and "endpoint" not in text.lower():
        raise SystemExit("Frontend API contract does not contain endpoint integration")
    print(json.dumps({
        "backend_openapi_paths": len(paths),
        "required_paths_present": True,
        "frontend_contract": str(FRONTEND_CONTRACT),
        "status": "pending_endpoint_integration",
    }, indent=2))


if __name__ == "__main__":
    main()
