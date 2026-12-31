import argparse
import os
import subprocess
from pathlib import Path


def run(command: list[str], env: dict[str, str]) -> None:
    subprocess.run(command, env=env, check=True)


def backup(database_url: str, output: Path) -> None:
    env = os.environ.copy()
    env["PGPASSWORD"] = database_url.rsplit(":", 1)[-1].split("@", 1)[0]
    run(["pg_dump", "--format=custom", "--dbname", database_url, "--file", str(output)], env)


def restore(database_url: str, input_file: Path) -> None:
    env = os.environ.copy()
    env["PGPASSWORD"] = database_url.rsplit(":", 1)[-1].split("@", 1)[0]
    run(["pg_restore", "--clean", "--if-exists", "--dbname", database_url, str(input_file)], env)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["backup", "restore"])
    parser.add_argument("--database-url", required=True)
    parser.add_argument("--file", required=True)
    args = parser.parse_args()
    path = Path(args.file)
    if args.action == "backup":
        path.parent.mkdir(parents=True, exist_ok=True)
        backup(args.database_url, path)
    else:
        restore(args.database_url, path)


if __name__ == "__main__":
    main()
