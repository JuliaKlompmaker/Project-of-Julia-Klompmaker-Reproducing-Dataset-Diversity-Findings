# Adapted from src/data/dataset.py in
# https://github.com/TheoSourget/dataset_diversity_evaluation
# (Sourget et al., 2026), base commit 78c2894.
# Modified for Harvard-GF: only the Harvard-GF label/metadata extraction is kept.

from pathlib import Path
import glob

from loguru import logger
from tqdm import tqdm
import numpy as np
import pandas as pd
import typer

from src.config import PROCESSED_DATA_DIR, RAW_DATA_DIR


app = typer.Typer()

RACE_CODES = {"Asian": 0, "Black or African American": 1, "White or Caucasian": 2}
FIELDS = ["age", "male", "race", "hispanic", "language", "maritalstatus", "glaucoma", "md"]


def harvardgf_build_labels(split_dir: str):
    """Extract labels and metadata from the .npz files of one split.

    split_dir is one of "Training", "Validation", "Test".
    """
    files = sorted(glob.glob(str(Path(RAW_DATA_DIR) / "dataset" / split_dir / "*.npz")))
    assert files, f"No .npz files found for split {split_dir} in {RAW_DATA_DIR / 'dataset'}"

    rows = []
    for f in tqdm(files):
        z = np.load(f, allow_pickle=True)
        row = {k: z[k].item() for k in FIELDS}
        row["img_id"] = Path(f).name
        row["split_dir"] = split_dir
        row["label"] = row["glaucoma"]
        rows.append(row)

    df = pd.DataFrame(rows)
    df["race_code"] = df["race"].map(RACE_CODES)
    assert df["race_code"].notna().all()

    out = Path(PROCESSED_DATA_DIR) / "harvardgf"
    out.mkdir(parents=True, exist_ok=True)
    df.to_csv(out / f"{split_dir.lower()}_labels.csv")


@app.command()
def main():
    """Create the label and metadata CSVs for all three Harvard-GF splits."""
    for split in ["Training", "Validation", "Test"]:
        logger.info(f"Harvard-GF labels: {split}")
        harvardgf_build_labels(split)
    logger.success("Harvard-GF label files written.")


if __name__ == "__main__":
    app()
