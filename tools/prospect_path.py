"""Locate the prospect checkout before the weekly job installs dependencies or changes directory."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def source_dir():
    override = os.environ.get("PROSPECT_ROOT")
    if override:
        return Path(override).expanduser().resolve()
    default = ROOT.parent / "nfl-prospect-model"
    alternate = ROOT.parent / "NFL-prospect-model"
    if alternate.is_dir():
        if default.is_dir() and not default.samefile(alternate):
            raise ValueError("Found both NFL-prospect-model and nfl-prospect-model. Set PROSPECT_ROOT to select one.")
        return alternate
    # The public package can import the pricing code without a prospect checkout.
    return default


if __name__ == "__main__":
    try:
        print(source_dir())
    except ValueError as exc:
        raise SystemExit(str(exc))
