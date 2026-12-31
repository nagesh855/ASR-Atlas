from pathlib import Path
import shutil

import pytest


@pytest.mark.skipif(
    shutil.which("pg_dump") is None or shutil.which("pg_restore") is None,
    reason="PostgreSQL backup tools unavailable",
)
def test_backup_restore_tools_available() -> None:
    assert Path(shutil.which("pg_dump")).exists()
    assert Path(shutil.which("pg_restore")).exists()
