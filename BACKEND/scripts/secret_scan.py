from pathlib import Path
import re


ROOT = Path(__file__).parents[1]
PATTERNS = [
    re.compile(r"(?i)(api[_-]?key|secret[_-]?key|password)\s*[=:]\s*[\"'][^\"']+[\"']"),
    re.compile(r"AIza[0-9A-Za-z_-]{20,}"),
    re.compile(r"-----BEGIN (RSA|EC|PRIVATE) KEY-----"),
]
PLACEHOLDER_VALUES = {
    "change-this-bootstrap-password",
    "development-only-change-before-production",
    "change_me",
    "<approved key>",
    "<approved websocket url>",
}


def main() -> None:
    findings = []
    for path in ROOT.rglob("*"):
        if not path.is_file() or ".git" in path.parts or "node_modules" in path.parts:
            continue
        if path.suffix.lower() in {".png", ".jpg", ".jpeg", ".pdf", ".pyc"}:
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        for pattern in PATTERNS:
            if pattern.search(text):
                match = pattern.search(text)
                matched = match.group(0) if match else ""
                if not any(placeholder in matched for placeholder in PLACEHOLDER_VALUES):
                    findings.append(str(path))
                    break
    if findings:
        raise SystemExit("Potential secrets found:\n" + "\n".join(findings))
    print("No potential secrets found")


if __name__ == "__main__":
    main()
