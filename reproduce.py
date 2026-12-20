"""Compare a fresh training run to the release without replacing research files."""

from contextlib import chdir
from pathlib import Path
from shutil import copy
from tempfile import TemporaryDirectory

from train import train
from runtime import artifact
import pandas as pd


def reproduce():
    root = Path(__file__).resolve().parent
    reference = artifact()
    with TemporaryDirectory() as tmp, chdir(tmp):
        Path("data").mkdir()
        copy(root / "analysis.sql", "analysis.sql")
        if (root / "data/uci.zip").exists():
            copy(root / "data/uci.zip", "data/uci.zip")
        rebuilt = train()
        for key in ("validation", "performance", "counts"):
            pd.testing.assert_frame_equal(
                rebuilt[key],
                reference[key],
                check_dtype=False,
                atol=1e-9,
                rtol=1e-9,
                check_like=True,
            )
        if rebuilt["winner"] != reference["winner"]:
            raise ValueError("Selection changed")
        print("MATCH")


if __name__ == "__main__":
    reproduce()
