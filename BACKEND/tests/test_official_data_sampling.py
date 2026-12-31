import os
from pathlib import Path

import pandas as pd
import pytest


SOURCE = os.getenv("OFFICIAL_SOURCE_DATA_PATH")


@pytest.mark.skipif(
    not SOURCE or not Path(SOURCE).exists(),
    reason="OFFICIAL_SOURCE_DATA_PATH unavailable",
)
def test_20_official_villages_or_works() -> None:
    path = Path(SOURCE)
    if path.suffix.lower() == ".csv":
        frame = pd.read_csv(path)
    else:
        frame = pd.read_excel(path)
    candidates = [
        column
        for column in ["village", "habitation", "work", "work_name", "work_code"]
        if column in frame.columns
    ]
    assert candidates, "Official source lacks village/habitation/work column"
    column = candidates[0]
    sample = frame[column].dropna().drop_duplicates().sample(
        n=min(20, len(frame[column].dropna().drop_duplicates())),
        random_state=20261231,
    )
    assert len(sample) >= 20
