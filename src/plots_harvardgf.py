# Adapted from src/plots.py in
# https://github.com/TheoSourget/dataset_diversity_evaluation
# (Sourget et al., 2026), base commit 78c2894.
# Made for Harvard-GF based in the original plots.py.

from pathlib import Path

import numpy as np
import pandas as pd
import seaborn as sns
import matplotlib.pyplot as plt
from scipy import stats

from src.config import FIGURES_DIR, INTERIM_DATA_DIR, PROCESSED_DATA_DIR


def harvardgf_metrics_ranking_correlation_matrix(
    metrics_path,
    auc_path,
):
    """
    Reproduce the ranking-analysis from Sourget et al. for Harvard-GF.

    The function:
        1. Loads diversity metrics.
        2. Loads downstream AUC results.
        3. Computes dataset rankings for each metric.
        4. Visualises the rankings.
        5. Computes Spearman correlations between rankings.
        6. Visualises the ranking correlation matrix.
    """
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)

    metric_name_to_table = {
        "inception_score": "IS",
        "fid": "FID",
        "vs_pixel": "VS_pix",
        "vs_hog": "VS_hog",
        "vs_inception": "VS_Inception",
        "metadata_similarity": "Metadata",
        "AUC": "AUC",
    }

    # LOAD DIVERSITY METRICS

    csv_metrics = pd.read_csv(
        metrics_path,
        index_col="metric_name",
    )

    # keep only point estimates from:
    # estimate_lowerCI_upperCI
    csv_metrics = csv_metrics.map(
        lambda x: float(str(x).split("_")[0])
    )

    # Remove metrics that were not computed for Harvard-GF
    csv_metrics = csv_metrics.drop(
        index=["rougeL", "semantic_similarity"],
        errors="ignore"
    )

    # LOAD AUC RESULTS

    auc_df = pd.read_csv(
        auc_path,
        index_col="model",
    )

    csv_metrics.loc["AUC"] = auc_df["mean_auc"]

    print("\nMetrics:")
    print(csv_metrics)

    # COMPUTE RANKINGS

    ascending = {
        "inception_score": False,
        "fid": True,
        "vs_pixel": False,
        "vs_hog": False,
        "vs_inception": False,
        "metadata_similarity": True,
        "AUC": False,
    }

    rankings = []
    print(csv_metrics.index) #cheking if its right
    for metric in csv_metrics.index:

        rank = (
            csv_metrics.loc[metric]
            .rank(
                ascending=ascending[metric],
                method="dense",
            )
            .astype(int)
            .to_numpy()
        )

        rankings.append(rank)

    rankings = np.array(rankings)

    # RANKING MATRIX

    fig = plt.figure(figsize=(8, 4))

    sns.heatmap(
        rankings,
        annot=True,
        fmt="d",
        cmap="coolwarm",
        vmin=1,
        vmax=6,
        xticklabels=csv_metrics.columns,
        yticklabels=[
            metric_name_to_table[m]
            for m in csv_metrics.index
        ],
    )

    plt.title(
        "Ranking of Harvard-GF scenarios for each metric"
    )

    plt.tight_layout()

    fig.savefig(
        FIGURES_DIR /
        "harvardgf_metrics_ranking_values.png",
        dpi=300,
        bbox_inches="tight",
    )

    # CORRELATION MATRIX

    corrs = stats.spearmanr(
        rankings,
        axis=1,
    ).statistic

    mask = np.tril(
        np.ones_like(corrs, dtype=bool)
    )

    fig = plt.figure(figsize=(7, 6))

    sns.heatmap(
        corrs,
        annot=True,
        cmap="BrBG",
        vmin=-1,
        vmax=1,
        mask=mask,
        xticklabels=[
            metric_name_to_table[m]
            for m in csv_metrics.index
        ],
        yticklabels=[
            metric_name_to_table[m]
            for m in csv_metrics.index
        ],
    )

    plt.title(
        "Correlation between metric rankings"
    )

    plt.tight_layout()

    fig.savefig(
        FIGURES_DIR /
        "harvardgf_metrics_ranking_correlation.png",
        dpi=300,
        bbox_inches="tight",
    )

    print("\nCorrelation matrix:")
    print(
        pd.DataFrame(
            corrs,
            index=metric_name_to_table.values(),
            columns=metric_name_to_table.values(),
        )
    )

    # PRINT AUC COLUMN ONLY

    auc_idx = list(csv_metrics.index).index("AUC")

    print("\nCorrelation with AUC:\n")

    for i, metric in enumerate(csv_metrics.index):
        if metric == "AUC":
            continue

        print(
            f"{metric:20s}"
            f" spearman={corrs[i, auc_idx]:.3f}"
        )


if __name__ == "__main__":


    harvardgf_metrics_ranking_correlation_matrix(
        INTERIM_DATA_DIR / "diversity_metrics_harvardgf_fixed.csv",
        PROCESSED_DATA_DIR / "harvardgf_aucs.csv",
    )
