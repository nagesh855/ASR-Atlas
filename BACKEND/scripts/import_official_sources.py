import argparse
from pathlib import Path

from app.db.session import get_sessionmaker
from app.services.official_data_import import import_official_sources


def main() -> None:
    default_source_dir = Path(__file__).resolve().parents[1] / "data" / "source"
    parser = argparse.ArgumentParser(
        description="Import the supplied ASR district KML and workbook data."
    )
    parser.add_argument("--source-dir", type=Path, default=default_source_dir)
    args = parser.parse_args()

    db = get_sessionmaker()()
    try:
        results = import_official_sources(db, args.source_dir)
        for filename, result in results.items():
            if result["skipped"]:
                print(f"{filename}: already imported; skipped")
            else:
                print(
                    f"{filename}: imported {result['imported']} of {result['total']} "
                    f"records; {result['verification']} need field verification"
                )
    finally:
        db.close()


if __name__ == "__main__":
    main()
