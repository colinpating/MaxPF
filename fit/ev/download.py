"""Only public nflverse feeds. Never substitute last week's file on an error."""

from pathlib import Path
import sys
import urllib.request
import tempfile

URL = "https://github.com/nflverse/nflverse-data/releases/download"


def files(t):
    return [
        f"pbp/play_by_play_{t}.parquet",
        f"pfr_advstats/advstats_week_rush_{t}.parquet",
        "nextgen_stats/ngs_rushing.csv.gz",
    ]


if __name__ == "__main__":
    root = Path(sys.argv[1])
    for path in files(int(sys.argv[2])):
        destination = root / Path(path).name
        with tempfile.TemporaryDirectory(dir=root) as tmp:
            saved = Path(tmp) / destination.name
            urllib.request.urlretrieve(URL + "/" + path, saved)
            with saved.open("rb") as src:
                if not src.read(4).startswith(
                    b"PAR1" if saved.suffix == ".parquet" else b"\x1f\x8b"
                ):
                    raise ValueError(f"Bad file {path}")
            saved.replace(destination)
