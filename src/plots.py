"""Figure generation with one consistent visual language.

Every figure is written twice: a vector PDF for the report and a 300 dpi PNG
for slides.  Using a single style module keeps typography, colour and sizing
consistent across the report, so no further manual work is required when a
figure is regenerated.
"""

from __future__ import annotations

from pathlib import Path
from typing import Dict, Sequence

import matplotlib

matplotlib.use("Agg")  # headless rendering; required for reproducible runs

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from . import config

# A small, colour-blind friendly palette (Okabe-Ito subset).
PALETTE = {
    "blue": "#0072B2",
    "orange": "#E69F00",
    "green": "#009E73",
    "red": "#D55E00",
    "purple": "#CC79A7",
    "grey": "#7F7F7F",
}


def set_style() -> None:
    """Apply the project-wide matplotlib style."""
    plt.rcParams.update(
        {
            "figure.dpi": 120,
            "savefig.dpi": 300,
            "font.family": "DejaVu Sans",
            "font.size": 9,
            "axes.titlesize": 10,
            "axes.labelsize": 9,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.grid": True,
            "grid.alpha": 0.25,
            "grid.linewidth": 0.5,
            "legend.frameon": False,
            "figure.autolayout": False,
        }
    )


def save_figure(figure: plt.Figure, name: str) -> Dict[str, Path]:
    """Save a figure as PDF (report) and PNG (slides)."""
    config.FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    pdf_path = config.FIGURES_DIR / f"{name}.pdf"
    png_path = config.FIGURES_DIR / f"{name}.png"
    figure.savefig(pdf_path, bbox_inches="tight")
    figure.savefig(png_path, bbox_inches="tight", dpi=300)
    plt.close(figure)
    return {"pdf": pdf_path, "png": png_path}


def plot_target_distribution(target: pd.Series, threshold: int = config.NG_THRESHOLD) -> plt.Figure:
    """Histogram of the defect count with the operational NG limit marked."""
    figure, axes = plt.subplots(1, 2, figsize=(7.2, 2.8))

    axes[0].hist(target, bins=50, color=PALETTE["blue"], alpha=0.85, edgecolor="white", linewidth=0.4)
    axes[0].axvline(threshold, color=PALETTE["red"], linestyle="--", linewidth=1.2, label=f"NG limit = {threshold}")
    axes[0].set_xlabel("E-SD-Damage count (Y)")
    axes[0].set_ylabel("Runs")
    axes[0].set_title("(a) Raw distribution")
    axes[0].legend()

    axes[1].hist(np.log1p(target), bins=50, color=PALETTE["green"], alpha=0.85, edgecolor="white", linewidth=0.4)
    axes[1].axvline(np.log1p(threshold), color=PALETTE["red"], linestyle="--", linewidth=1.2)
    axes[1].set_xlabel("log(1 + Y)")
    axes[1].set_title("(b) Log scale, showing right skew")
    figure.tight_layout()
    return figure


def plot_target_by_group(
    frame: pd.DataFrame, group_column: str, target_column: str = config.TARGET
) -> plt.Figure:
    """Box plot of the target per level of a categorical column."""
    levels = sorted(frame[group_column].astype(str).unique())
    data = [frame.loc[frame[group_column].astype(str) == level, target_column].values for level in levels]

    figure, axis = plt.subplots(figsize=(5.4, 3.0))
    box = axis.boxplot(data, tick_labels=levels, patch_artist=True, widths=0.55, showfliers=False)
    for patch in box["boxes"]:
        patch.set_facecolor(PALETTE["blue"])
        patch.set_alpha(0.55)
    for median in box["medians"]:
        median.set_color(PALETTE["red"])
        median.set_linewidth(1.4)

    axis.axhline(config.NG_THRESHOLD, color=PALETTE["red"], linestyle="--", linewidth=1.0)
    axis.set_xlabel(group_column)
    axis.set_ylabel("E-SD-Damage count")
    axis.set_title(f"Target distribution by {group_column}")
    figure.tight_layout()
    return figure


def plot_gas_effect(gas_table: pd.DataFrame) -> plt.Figure:
    """Mean damage and NG rate against the CF4 fraction of the gas recipe."""
    figure, axis = plt.subplots(figsize=(5.4, 3.0))
    labels = [f"{row.cf4_share_pct:.0f}%" for row in gas_table.itertuples()]
    axis.bar(labels, gas_table["target_mean"], color=PALETTE["blue"], alpha=0.8, label="Mean damage")
    axis.set_xlabel("CF4 share of total gas flow (CF4 / (CF4 + O2))")
    axis.set_ylabel("Mean E-SD-Damage", color=PALETTE["blue"])
    axis.tick_params(axis="y", labelcolor=PALETTE["blue"])

    twin = axis.twinx()
    twin.plot(labels, gas_table["ng_rate_pct"], color=PALETTE["red"], marker="o", linewidth=1.6, label="NG rate")
    twin.set_ylabel("NG rate (%)", color=PALETTE["red"])
    twin.tick_params(axis="y", labelcolor=PALETTE["red"])
    twin.grid(False)

    axis.set_title("Damage and NG rate by gas recipe")
    figure.tight_layout()
    return figure


def plot_correlation_heatmap(
    frame: pd.DataFrame, columns: Sequence[str], target_column: str = config.TARGET
) -> plt.Figure:
    """Correlation heatmap of the selected columns plus the target."""
    selection = [column for column in columns if column in frame.columns]
    correlation = frame[selection + [target_column]].corr()

    figure, axis = plt.subplots(figsize=(7.0, 5.6))
    image = axis.imshow(correlation, cmap="RdBu_r", vmin=-1, vmax=1)
    axis.set_xticks(range(len(correlation)))
    axis.set_yticks(range(len(correlation)))
    axis.set_xticklabels(correlation.columns, rotation=90, fontsize=6)
    axis.set_yticklabels(correlation.columns, fontsize=6)
    axis.set_title("Correlation structure of the leading features")
    figure.colorbar(image, ax=axis, fraction=0.046, pad=0.04, label="Pearson r")
    figure.tight_layout()
    return figure


def plot_model_comparison(summary: pd.DataFrame) -> plt.Figure:
    """Horizontal bar chart of out-of-fold RMSE per model."""
    ordered = summary.sort_values("rmse", ascending=True)
    figure, axes = plt.subplots(1, 2, figsize=(7.2, 3.0), sharey=True)

    axes[0].barh(ordered["model"], ordered["rmse"], color=PALETTE["blue"], alpha=0.85)
    axes[0].set_xlabel("Out-of-fold RMSE (counts)")
    axes[0].set_title("(a) Absolute error")
    axes[0].invert_yaxis()

    axes[1].barh(ordered["model"], ordered["spearman"], color=PALETTE["green"], alpha=0.85)
    axes[1].set_xlabel("Out-of-fold Spearman rho")
    axes[1].set_title("(b) Ranking ability")
    axes[1].axvline(0, color="black", linewidth=0.6)

    figure.tight_layout()
    return figure


def plot_importance(
    table: pd.DataFrame,
    value_column: str,
    label_column: str,
    title: str,
    xlabel: str | None = None,
) -> plt.Figure:
    """Horizontal bar chart for any importance table.

    `xlabel` lets the caller give the axis a human-readable unit; without it the
    raw column name (e.g. `relative_pct`) would be printed, which is meaningless
    to a reader of the report.
    """
    ordered = table.sort_values(value_column, ascending=True)
    figure, axis = plt.subplots(figsize=(5.4, max(2.6, 0.28 * len(ordered) + 1.0)))
    axis.barh(ordered[label_column], ordered[value_column], color=PALETTE["purple"], alpha=0.85)
    axis.set_xlabel(xlabel if xlabel else value_column)
    axis.set_title(title)
    figure.tight_layout()
    return figure


def plot_partial_dependence(curves: Dict[str, pd.DataFrame]) -> plt.Figure:
    """Grid of one-dimensional partial-dependence curves."""
    n_curves = len(curves)
    n_columns = 2
    n_rows = int(np.ceil(n_curves / n_columns))
    figure, axes = plt.subplots(n_rows, n_columns, figsize=(7.2, 2.4 * n_rows), squeeze=False)

    for position, (name, table) in enumerate(curves.items()):
        axis = axes[position // n_columns][position % n_columns]
        axis.plot(table[name], table["prediction_mean"], color=PALETTE["blue"], linewidth=1.6)
        axis.set_xlabel(name)
        axis.set_ylabel("Predicted damage")
        axis.set_title(name, fontsize=9)

    for position in range(n_curves, n_rows * n_columns):
        axes[position // n_columns][position % n_columns].axis("off")

    figure.tight_layout()
    return figure


def plot_predicted_vs_actual(y_true: np.ndarray, y_pred: np.ndarray, model_name: str) -> plt.Figure:
    """Scatter of predicted against observed damage with the identity line."""
    figure, axis = plt.subplots(figsize=(4.6, 3.6))
    axis.scatter(y_true, y_pred, s=9, alpha=0.45, color=PALETTE["blue"], edgecolors="none")
    limit = [min(np.min(y_true), np.min(y_pred)), max(np.max(y_true), np.max(y_pred))]
    axis.plot(limit, limit, color=PALETTE["red"], linestyle="--", linewidth=1.0)
    axis.axhline(config.NG_THRESHOLD, color=PALETTE["grey"], linestyle=":", linewidth=0.9)
    axis.axvline(config.NG_THRESHOLD, color=PALETTE["grey"], linestyle=":", linewidth=0.9)
    axis.set_xlabel("Observed damage")
    axis.set_ylabel("Predicted damage")
    axis.set_title(f"Out-of-fold predictions - {model_name}")
    figure.tight_layout()
    return figure


def plot_incremental_r2(table: pd.DataFrame) -> plt.Figure:
    """Step plot of cross-validated R^2 as feature blocks are added."""
    figure, axis = plt.subplots(figsize=(5.4, 3.0))
    positions = np.arange(len(table))
    axis.plot(positions, table["oof_r2"], marker="o", color=PALETTE["blue"], linewidth=1.6)
    axis.set_xticks(positions)
    axis.set_xticklabels(table["added_block"], rotation=30, ha="right", fontsize=8)
    axis.set_ylabel("Out-of-fold R-squared")
    axis.set_title("Marginal value of each sensor block")
    figure.tight_layout()
    return figure


def plot_ablation(table: pd.DataFrame, metric: str = "rmse") -> plt.Figure:
    """Bar chart comparing the ablation variants."""
    figure, axis = plt.subplots(figsize=(5.6, 2.9))
    axis.bar(table["variant"], table[metric], color=PALETTE["orange"], alpha=0.85)
    axis.set_ylabel(metric.upper())
    axis.set_title("Ablation of design decisions")
    axis.tick_params(axis="x", rotation=20)
    figure.tight_layout()
    return figure


def plot_tool_heterogeneity(
    frame: pd.DataFrame,
    column: str,
    tools: Sequence[str],
    target_column: str = config.TARGET,
) -> plt.Figure:
    """Scatter of the target against one feature, one panel per tool.

    The figure is the visual form of the central finding: the same physical
    relationship appears in several tools but with different intercepts and
    different slopes, which is why a pooled model and a per-tool model disagree.
    """
    n_columns = 3
    n_rows = int(np.ceil(len(tools) / n_columns))
    figure, axes = plt.subplots(n_rows, n_columns, figsize=(7.2, 2.2 * n_rows), squeeze=False)

    for position, tool in enumerate(tools):
        axis = axes[position // n_columns][position % n_columns]
        subset = frame[frame["EQP_ID"].astype(str) == str(tool)]
        x = subset[column].to_numpy(dtype=float)
        y = subset[target_column].to_numpy(dtype=float)

        axis.scatter(x, y, s=8, alpha=0.45, color=PALETTE["blue"], edgecolors="none")

        if np.std(x) > 0 and len(x) > 2:
            # Closed-form least squares on centred data.  Using the explicit
            # formula instead of polyfit avoids a rank warning caused by the
            # narrow numeric range of the gas ratio.
            x_mean = float(np.mean(x))
            y_mean = float(np.mean(y))
            x_centred = x - x_mean
            slope = float(np.dot(x_centred, y - y_mean) / np.dot(x_centred, x_centred))
            intercept = y_mean - slope * x_mean
            grid = np.linspace(x.min(), x.max(), 50)
            axis.plot(grid, slope * grid + intercept, color=PALETTE["red"], linewidth=1.4)
            correlation = float(np.corrcoef(x, y)[0, 1])
            axis.set_title(f"{tool}  (r = {correlation:+.2f}, n = {len(x)})", fontsize=8)
        else:
            axis.set_title(f"{tool}  (constant recipe, n = {len(x)})", fontsize=8)

        axis.axhline(config.NG_THRESHOLD, color=PALETTE["grey"], linestyle=":", linewidth=0.8)
        axis.tick_params(labelsize=7)

    for position in range(len(tools), n_rows * n_columns):
        axes[position // n_columns][position % n_columns].axis("off")

    figure.suptitle(f"{column} versus damage, split by tool", fontsize=10)
    figure.tight_layout()
    return figure


def plot_protocol_bars(combined: pd.DataFrame, metric: str = "r2") -> plt.Figure:
    """Heatmap of a metric for every (model, protocol) pair.

    A heatmap is used instead of grouped bars because the point of the figure is
    the *contrast between protocols* for the same model, not the ranking of the
    models themselves.
    """
    pivot = combined.pivot_table(index="model", columns="protocol", values=metric)
    order = ["random_pooled", "leave_one_tool_out", "within_tool", "within_tool_pooled"]
    pivot = pivot.reindex(columns=[column for column in order if column in pivot.columns])

    figure, axis = plt.subplots(figsize=(6.6, 0.42 * len(pivot) + 1.4))
    limit = 0.6 if metric == "r2" else None
    image = axis.imshow(
        pivot.values,
        cmap="RdYlGn",
        vmin=-0.3 if metric == "r2" else None,
        vmax=limit,
        aspect="auto",
    )

    axis.set_xticks(range(len(pivot.columns)))
    axis.set_xticklabels(
        [column.replace("_", "\n") for column in pivot.columns], fontsize=8
    )
    axis.set_yticks(range(len(pivot.index)))
    axis.set_yticklabels(pivot.index, fontsize=8)

    for row in range(pivot.shape[0]):
        for column in range(pivot.shape[1]):
            value = pivot.values[row, column]
            if np.isnan(value):
                axis.text(column, row, "n/a", ha="center", va="center", fontsize=7, color=PALETTE["grey"])
            else:
                axis.text(column, row, f"{value:.2f}", ha="center", va="center", fontsize=7)

    axis.set_title(f"Out-of-fold {metric.upper()} by evaluation protocol")
    figure.colorbar(image, ax=axis, fraction=0.03, pad=0.02)
    figure.tight_layout()
    return figure
