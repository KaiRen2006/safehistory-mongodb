"""Draw the report figures from the CSV files in results/ (no database needed).

Fig. 3  fig3_storage_versions.png    stored KB per record vs. versions
Fig. 4  fig4_update_latency.png      mean update time per design
Fig. 5  fig5_rebuild_work.png        rebuild work: update-count rule vs. size rule
Fig. 6  fig6_tamper_corrupt.png      detection rate of the corrupt attack
Fig. 7  fig7_storage_scaling.png     stored KB per record vs. number of records
"""
import os
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

R = "results"
# Figures are drawn at the size they have in the two-column report (3.5 in wide).
plt.rcParams.update({"font.size": 6.5, "axes.titlesize": 7, "axes.labelsize": 6.5,
                     "xtick.labelsize": 6, "ytick.labelsize": 6, "legend.fontsize": 5.5,
                     "axes.linewidth": 0.6, "lines.linewidth": 1.3, "lines.markersize": 4})
W, H = 3.5, 2.15
LABEL = {"copy_everything": "Copy-everything", "changes_only": "Changes-only",
         "inside_record": "Inside-record", "aeon_style": "Anchor+delta (AeonG-style)",
         "safe_history": "SafeHistory"}
COLOR = {"copy_everything": "#d62728", "changes_only": "#ff7f0e", "inside_record": "#9467bd",
         "aeon_style": "#1f77b4", "safe_history": "#2ca02c"}
MARK = {"copy_everything": "o", "changes_only": "s", "inside_record": "^",
        "aeon_style": "D", "safe_history": "*"}


def _save(name):
    plt.tight_layout()
    plt.savefig(os.path.join(R, name), dpi=400)
    plt.close()
    print("saved", os.path.join(R, name))


def _lines(csv, x, xlabel, title, out):
    df = pd.read_csv(os.path.join(R, csv))
    plt.figure(figsize=(W, H))
    for d in LABEL:
        s = df[df["design"] == d]
        plt.plot(s[x], s["avg_kb"], marker=MARK[d], color=COLOR[d], label=LABEL[d])
    plt.title(title, fontweight="bold")
    plt.xlabel(xlabel); plt.ylabel("KB per record")
    plt.grid(True, linestyle="--", alpha=0.6)
    plt.legend(loc="upper center" if x == "records" else "upper left", ncol=3 if x == "records" else 1)
    if x == "records":
        plt.xscale("log"); plt.xticks(df[x].unique(), [f"{v:,}" for v in df[x].unique()])
        plt.ylim(0, df["avg_kb"].max() * 1.6)
    else:
        plt.xticks(df[x].unique())
    _save(out)


def _bars(labels, values, colors, ylabel, title, out, fmt, ylim=None, err=None):
    plt.figure(figsize=(W, H))
    bars = plt.bar(labels, values, color=colors, yerr=err, capsize=2, error_kw={"linewidth": 0.7})
    top = max(values)
    for i, (b, v) in enumerate(zip(bars, values)):
        e = err[i] if err is not None else 0
        plt.text(b.get_x() + b.get_width() / 2, v + e + top * 0.015, fmt(v), ha="center", va="bottom", fontsize=6, fontweight="bold")
    plt.title(title, fontweight="bold"); plt.ylabel(ylabel)
    plt.xticks(rotation=20, ha="right", fontsize=5.5)
    plt.ylim(0, ylim or (top + (max(err) if err is not None else 0)) * 1.15)
    plt.grid(True, axis="y", linestyle="--", alpha=0.5)
    _save(out)


def main():
    _lines("storage_versions.csv", "versions", "Number of versions per record",
           "Stored size per record vs. versions", "fig3_storage_versions.png")
    _lines("storage_scaling.csv", "records", "Number of records (20 versions each)",
           "Stored size per record vs. records", "fig7_storage_scaling.png")

    lat = pd.read_csv(os.path.join(R, "latency.csv"))
    _bars([LABEL[d] for d in lat["design"]], list(lat["update_us_mean"] / 1000),
          [COLOR[d] for d in lat["design"]], "Mean update time (ms)",
          "Mean update time (error bars: sd of 5 rounds)", "fig4_update_latency.png",
          lambda v: f"{v:.2f} ms", err=list(lat["update_us_sd"] / 1000))

    tam = pd.read_csv(os.path.join(R, "tamper.csv"))
    c = tam[tam["attack"] == "corrupt"]
    _bars([LABEL[d] for d in c["design"]], list(c["rate_pct"]), [COLOR[d] for d in c["design"]],
          "Attacks detected (%)", "Corrupt attack: detection rate (50 trials)",
          "fig6_tamper_corrupt.png", lambda v: f"{v:.0f}%", ylim=115)

    a = pd.read_csv(os.path.join(R, "anchor_comparison.csv"))
    fig, axes = plt.subplots(1, 2, figsize=(W, 1.5), sharey=True)
    metrics = [("mean_bytes", "mean"), ("p95_bytes", "p95"), ("worst_bytes", "worst")]
    for ax, v in zip(axes, sorted(a["versions"].unique())):
        for i, (d, hatch) in enumerate([("aeon_style", ""), ("safe_history", "//")]):
            row = a[(a["design"] == d) & (a["versions"] == v)].iloc[0]
            vals = [float(row[m]) for m, _ in metrics]
            xs = [p + (i - 0.5) * 0.38 for p in range(3)]
            bars = ax.bar(xs, vals, 0.38, color=COLOR[d], hatch=hatch, edgecolor="white",
                          label=LABEL[d])
            for x, val in zip(xs, vals):
                ax.text(x, val + 100, f"{val:,.0f}", ha="center", va="bottom", fontsize=4.5)
        ax.set_xticks(range(3)); ax.set_xticklabels([n for _, n in metrics])
        ax.set_title(f"{v} versions", fontweight="bold")
        ax.grid(True, axis="y", linestyle="--", alpha=0.5)
        ax.set_ylim(0, a[["mean_bytes", "p95_bytes", "worst_bytes"]].values.max() * 1.4)
    axes[0].set_ylabel("Delta bytes per rebuild")
    axes[0].legend(loc="upper left")
    _save("fig5_rebuild_work.png")


if __name__ == "__main__":
    main()
