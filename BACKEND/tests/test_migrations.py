import os
import subprocess
import sys
from pathlib import Path

from app.config import get_settings


def test_migration_upgrade_and_downgrade() -> None:
    root = Path(__file__).parents[1]
    env = os.environ.copy()
    env["DATABASE_URL"] = os.getenv("TEST_DATABASE_URL", get_settings().test_database_url)
    subprocess.run(
        [sys.executable, "-m", "alembic", "downgrade", "base"],
        cwd=root,
        env=env,
        check=True,
    )
    subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", "head"],
        cwd=root,
        env=env,
        check=True,
    )
    subprocess.run(
        [sys.executable, "-m", "alembic", "downgrade", "base"],
        cwd=root,
        env=env,
        check=True,
    )
    subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", "head"],
        cwd=root,
        env=env,
        check=True,
    )
