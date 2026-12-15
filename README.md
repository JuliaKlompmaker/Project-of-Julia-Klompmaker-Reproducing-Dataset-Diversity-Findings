# Reproducing Dataset Diversity Findings on Harvard-GF

This repository tests whether the relationships between dataset diversity
metrics and downstream classification performance reported by Sourget et al.
[1] generalise to a different medical imaging dataset, Harvard-GF [2]
(OCT retinal nerve fiber layer thickness maps, glaucoma classification).

Six training scenarios are built from the training split (_All_, _Female_,
_Male_, _Asian_, _Black_, _White_). For each scenario, image- and
metadata-based diversity metrics are computed and a ResNet-50 classifier is
trained. The scenario ranking of each metric is then compared with the ranking
by test AUC using Spearman's rank correlation. Harvard-GF has no text modality,
so the two text metrics (RougeL, semantic diversity) are returned as NaN.

This work was done as a research project at the IT University of Copenhagen.

### Results

The `results/` folder contains the metric and AUC files that the report's tables and figures are based on (`diversity_metrics_harvardgf_fixed.csv` and `harvardgf_aucs.csv`). It is a snapshot for checking the numbers, so the scripts do not read from it. The ranking and correlation figures are in `reports/figures/`.

Rerunning the pipeline writes new files to `data/interim/` and `data/processed/`, and `python -m src.plots_harvardgf` regenerates the figures from those. Small numerical differences from the snapshot are possible on a different GPU, but the scenario rankings should match.

## Credit to the original work

The diversity metric implementations, the dataset/metric/training structure and
the ranking-based evaluation approach come from the code released with:

> [1] Sourget, T., Claßen, N., Xu, J.J., van der Goot, R., Cheplygina, V.:
> Dataset diversity metrics and impact on classification models.
> arXiv:2603.15276 (2026).
> Code: https://github.com/TheoSourget/dataset_diversity_evaluation
> (base commit `78c2894`, MIT licence)

Adapted files carry an "Adapted from" header, and the original licence text is
in `THIRD_PARTY_NOTICES.md`.

**Adapted from [1]** (changed to work with Harvard-GF):

- metric implementations: Inception Score, FID, Vendi Score (pixel, HOG,
  Inception), metadata similarity (`src/metrics/compute_metrics.py`)
- configuration, downsampling and bootstrap utilities
  (`src/config.py`, `src/data/utils.py`)
- training and prediction scripts (`src/modeling/`)

**New in this project:**

- Harvard-GF label and metadata extraction (`src/data/dataset.py`)
- Harvard-GF PyTorch dataset and scenarios (`src/data/harvardgf_pytorch.py`)
- exploration of the RNFLT values, including the special values -2, -1 and 0
- five normalisation strategies (`raw`, `fixed`, `clip350`, `disc_zero`,
  `minmax`) and the normalisation experiment
- race-based scenarios replacing the scanner-based ones of the original study
- analysis of diversity rankings against AUC

The MorphoMNIST and PadChest code is not included.

## Repository structure

```
├── data/              <- not tracked (see "Data")
│   ├── raw/dataset/   <- Harvard-GF (Training/, Validation/, Test/)
│   ├── interim/       <- metric results (CSV)
│   └── processed/     <- label and metadata CSVs
├── jobs/              <- SLURM scripts for HPC execution
├── notebooks/         <- exploration and normalisation experiments
├── reportLogs/        <- logs of weekly meetings and notes
├── reports/figures    <- figures from run
├── results/           <- metric and auc files from run
├── src/
│   ├── config.py
│   ├── plots_harvardgf.py  <- rank correlations and figures
│   ├── data/          <- dataset.py, harvardgf_pytorch.py, utils.py
│   ├── metrics/       <- compute_metrics.py
│   └── modeling/      <- train_harvard.py, predict_harvard.py
├── requirements.txt
├── LICENSE
└── THIRD_PARTY_NOTICES.md
```

## Setup

```bash
git clone https://github.com/JuliaKlompmaker/Project-of-Julia-Klompmaker-Reproducing-Dataset-Diversity-Findings
cd Project-of-Julia-Klompmaker-Reproducing-Dataset-Diversity-Findings
conda create -n hgf-diversity python=3.11 -y
conda activate hgf-diversity
python -m pip install -r requirements.txt
```

For a GPU, install the PyTorch build that matches your CUDA version first, see
https://pytorch.org/get-started/locally/, and then run the last command. The
metrics are very slow on CPU, and the experiments in the report were run on a
GPU node of the ITU HPC cluster.

Tested with Python 3.11.

### Running on the ITU HPC cluster

On the ITU HPC cluster, Anaconda must first be loaded:

```bash
module load Anaconda3
eval "$(conda shell.bash hook)"
```

For the first-time setup, create the environment:

```bash
conda create -n hgf-diversity python=3.11 -y
conda activate hgf-diversity
```

Then install the dependencies:

```bash
python -m pip install -r requirements.txt
```

But if youre running on ITU HPC you might need to install CUDA 12.6 instead of the CUDA 13 installed in the requirements.txt. This should be done after installing the requirements:

```bash
python -m pip install torch torchvision \
    --index-url https://download.pytorch.org/whl/cu126
```

For subsequent sessions, only run:

```bash
module load Anaconda3
eval "$(conda shell.bash hook)"
conda activate hgf-diversity
```

Long-running experiments should be submitted as SLURM jobs rather than executed directly on the login node.

## Data

Download Harvard-GF from
https://huggingface.co/datasets/harvardairobotics/Harvard-GF. The dataset is
distributed under the CC BY-NC-ND 4.0 licence for non-commercial research, so
it is not included in this repository.

Place the three splits in this layout:

```
data/raw/dataset/Training/    (2,100 .npz files)
data/raw/dataset/Validation/  (300 .npz files)
data/raw/dataset/Test/        (900 .npz files)
```

Only the 2D RNFLT maps and the demographic metadata are used.

## Running the experiments

Run all commands from the repository root, in this order.

**1. Labels and metadata** (writes `data/processed/harvardgf/*_labels.csv`):

```bash
python -m src.data.dataset
```

**2. Diversity metrics** for one normalisation variant
(writes `data/interim/diversity_metrics_harvardgf_<norm>.csv`):

```bash
python -m src.metrics.compute_metrics --norm fixed
```

`--norm` is one of `raw`, `fixed` (default, used in the report), `clip350`,
`disc_zero`, `minmax`. Run the variants one after another, not at the same
time, because they share the FID reference statistics file. This step takes
hours; the SLURM script is in `jobs/`.

On the ITU HPC cluster, submit it from the repository root:

```bash
sbatch jobs/run_hgf_metrics.job fixed
```

The log records the git commit, and the conda environment is exported to `logs/env_<jobid>.yml`.

The resulting metrics are saved in:
data/interim/diversity_metrics_harvardgf_fixed.csv

**3. Classifiers** (five-fold cross-validation per scenario):

```bash
for config in All Female Male Asian Black White; do
    python -u -m src.modeling.train_harvard \
        --dataset-config $config --epochs 100 --patience 5 --batch-size 32 --lr 1e-4
done
```

**4. Test-set predictions and AUC:**

```bash
python -m src.modeling.predict_harvard
```

**5. Rank correlations between diversity metrics and AUC:**

```bash
python -m src.plots_harvardgf
```

This reads `data/interim/diversity_metrics_harvardgf_fixed.csv` and `data/processed/harvardgf_aucs.csv`, prints the Spearman correlations with AUC, and writes the figures to `reports/figures/`. It only uses the `fixed` normalisation.

Random seed 1907 is fixed in the metric script, as in the original code.

## Notes on the data

- The RNFLT maps contain special values: -2 (optic disc), -1 (optic rim) and 0. The meaning of -2 and -1 was confirmed by the dataset authors by email.
  The meaning of 0 is undocumented. See
  `notebooks/rnflt_exploration.ipynb` and the report (Methods and Limitations).
- Race is coded 0 (Asian), 1 (Black), 2 (White), as in the dataset
  documentation. Unknown values of ethnicity, language and marital status are
  coded -1. MD and TDS are not used as metadata.

## Licence

The code in this repository is released under the MIT licence (see `LICENSE`).
Code adapted from Sourget et al. is also MIT-licensed, see
`THIRD_PARTY_NOTICES.md`. The Harvard-GF data is not part of this repository
and has its own licence (CC BY-NC-ND 4.0).

## References

[1] Sourget, T., Claßen, N., Xu, J.J., van der Goot, R., Cheplygina, V.:
Dataset diversity metrics and impact on classification models.
arXiv:2603.15276 (2026).

[2] Harvard-GF dataset: https://huggingface.co/datasets/harvardairobotics/Harvard-GF
