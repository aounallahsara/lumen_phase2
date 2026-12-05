"""Evaluation charts (matplotlib is tolerated for plotting only; every value is computed by core.evaluation)."""
import io

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

COL = {"bow": "#8FA3B8", "f": "#5BAAB5", "tf": "#8E6BC4", "tfidf": "#2350D5",
       "dot": "#5BAAB5", "cosine": "#2350D5", "dice": "#8E6BC4", "jaccard": "#1F7A3D", "euclidean": "#C77D0A"}
LAB = {"bow": "BoW", "f": "F", "tf": "TF", "tfidf": "TF-IDF", "dot": "Dot", "cosine": "Cosine",
       "dice": "Dice", "jaccard": "Jaccard", "euclidean": "Euclid"}


def _base(title, xlabel, ylabel):
    fig, ax = plt.subplots(figsize=(6.2, 3.6))
    ax.set_title(title, loc="left", fontsize=11, color="#1C2733")
    ax.set_xlabel(xlabel, fontsize=9)
    ax.set_ylabel(ylabel, fontsize=9)
    ax.set_ylim(0, 1.02)
    ax.grid(axis="y", color="#E6E7E4")
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.tick_params(labelsize=8)
    return fig, ax


def recall_precision(title, series):
    """series: {key: 11 interpolated precisions}"""
    fig, ax = _base(title, "Recall", "Precision")
    xs = [i / 10 for i in range(11)]
    for k, ys in series.items():
        ax.plot(xs, ys, color=COL[k], label=LAB[k], lw=2)
    ax.legend(fontsize=8, frameon=False, ncol=5, loc="upper right")
    fig.tight_layout()
    return fig


def ap_by_query(series, classes):
    """series: {model: [AP per class]} grouped bars."""
    fig, ax = _base("Average precision by query", "Query class", "AP")
    w, n = 0.8 / max(1, len(series)), len(classes)
    for j, (k, ys) in enumerate(series.items()):
        ax.bar([i + j * w for i in range(n)], ys, w, color=COL[k], label=LAB[k])
    ax.set_xticks([i + 0.4 - w / 2 for i in range(n)])
    ax.set_xticklabels(classes, rotation=35, ha="right")
    ax.legend(fontsize=8, frameon=False, ncol=4)
    fig.tight_layout()
    return fig


def p_at_k(series):
    fig, ax = _base("P@k · cutoffs 1 to 50", "Cutoff k", "Precision")
    for k, ys in series.items():
        ax.plot(range(1, 51), ys, color=COL[k], label=LAB[k], lw=2)
    ax.legend(fontsize=8, frameon=False, ncol=4)
    fig.tight_layout()
    return fig


def png(fig):
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=160)
    plt.close(fig)
    return buf.getvalue()
