"""Build the six charts and a three-page study from the same tables."""

import textwrap
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import pandas as pd
import seaborn as sns
from matplotlib import pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages

INK = "#132d43"
TEAL = "#00796e"
RUST = "#c25024"
PALETTE = [TEAL, RUST]
TITLES = [
    "Scorecard records returned",
    "Usable values by check (%)",
    "SBOM field coverage (%)",
    "Identities and edges recovered",
    "Mean completeness after deletion (%)",
    "Visible nodes by depth (%)",
]


def draw(ax: plt.Axes, i: int, t: dict) -> None:
    ax.set_title(TITLES[i], loc="left", color=INK, weight="bold", pad=12, fontsize=12)
    if i == 0:
        s = t["sample"].set_index("ecosystem")
        s[["available", "missing"]].plot.barh(
            stacked=True, ax=ax, color=[TEAL, "#c2ced4"], width=0.45
        )
        for y, r in enumerate(s.itertuples()):
            ax.text(
                r.available / 2,
                y,
                f"{r.available} / {r.requested}",
                color="white",
                ha="center",
                va="center",
                weight="bold",
            )
        ax.set_ylabel("")
        ax.set_ylim(-0.5, 1.95)
        ax.legend(loc="upper center", ncol=2, frameon=False)
    elif i == 1:
        matrix = t["checks"].pivot(index="field", columns="ecosystem", values="percent")[
            ["npm", "PyPI"]
        ]
        sns.heatmap(
            matrix,
            annot=True,
            fmt=".1f",
            ax=ax,
            cmap=sns.light_palette(TEAL, as_cmap=True),
            vmin=0,
            vmax=100,
            cbar=False,
            linewidths=1,
        )
        ax.set(xlabel="", ylabel="")
        ax.tick_params(axis="y", rotation=0)
    elif i == 2:
        t["fields"].pivot(index="field", columns="fixture", values="percent").plot.barh(
            ax=ax, color=PALETTE, width=0.7
        )
        ax.set(xlim=(0, 100), ylabel="")
        ax.legend(ncol=2, loc="upper center", bbox_to_anchor=(0.5, -0.09), frameon=False)
    elif i == 3:
        r = t["retention"]
        r.pivot(index="kind", columns="stage", values="preserved")[["Syft", "GUAC"]].plot.bar(
            ax=ax, rot=0, color=PALETTE, width=0.6
        )
        ax.legend(frameon=False)
        ax.set(xlabel="", ylim=(0, 8))
        for c in ax.containers:
            ax.bar_label(c, padding=2)
    elif i == 4:
        for (label, g), color in zip(t["simulation"].groupby("mode", sort=False), PALETTE):
            ax.plot(g.removed_pct, g["mean"], marker="o", label=label, color=color)
            ax.fill_between(g.removed_pct, g.low, g.high, color=color, alpha=0.18)
        ax.legend(frameon=False, loc="upper left", fontsize=9)
        ax.set(xlabel="Rows removed (%)", ylim=(40, 85))
    else:
        d = t["depth"]
        ax.plot(d.depth, d.percent, marker="o", color=TEAL, linewidth=2)
        ax.set(xlabel="Shortest distance from the root", xticks=d.depth, ylim=(0, 110))
    sns.despine(ax=ax)


def packaging(table: pd.DataFrame) -> str:
    return " and ".join(
        f"{r.measured}/{r.measured + r.unavailable + r.absent} for {r.ecosystem}"
        for r in table.itertuples()
        if r.field == "Packaging"
    )


def render(t: dict, dest: Path, stamp: str) -> None:
    sns.set_theme(
        style="whitegrid",
        font_scale=0.9,
        rc={"axes.edgecolor": "#bdcbd1", "grid.color": "#e2e9ec", "text.color": INK},
    )
    folder = dest / "figures"
    folder.mkdir(parents=True, exist_ok=True)
    for i, name in enumerate(["coverage", "checks", "sbom", "guac", "sensitivity", "depth"]):
        fig, ax = plt.subplots(figsize=(7, 3.65), layout="constrained")
        draw(ax, i, t)
        fig.savefig(folder / (name + ".png"), dpi=160)
        plt.close(fig)
    s = t["sample"]
    o = t["osv"].iloc[0]
    f = t["fields"].query("field=='licenses'")
    g = t["retention"].query("stage=='GUAC'").set_index("kind")
    m = t["simulation"].query("removed_pct==50").set_index("mode")
    pages = [
        (
            "Equal retrieval can hide missing fields",
            f"Scorecard returned {s.available.sum()} usable records for {s.requested.sum()} manually selected repositories. We counted any value from 0 to 10 as measured. A zero is still an observation. We kept missing responses outside the check denominators.",
            f"Packaging had a numeric result in {packaging(t['checks'])}. Restricting assessments to the last 90 days gave {packaging(t['recent'])}.",
            "The sample favors established projects. Assessment dates and tool versions vary. These percentages describe data availability in the sample. They cannot establish which ecosystem is safer.",
        ),
        (
            "What survived the round trip?",
            f"Syft exported two fictional manifests as CycloneDX 1.5. We compared library identities and directed relationships with the fixture manifest. GUAC GraphQL returned {g.loc['packages', 'preserved']} expected identities and {g.loc['edges', 'preserved']} expected edges.",
            f"License metadata appeared on {f.present.sum()} of {f.total.sum()} components. Only the JavaScript lockfile supplied license fields. A blank field tells us nothing about the actual licensing of a project.",
            f"Separate OSV check: {o.returned} of {o.requested} fixed IDs returned records. Of these, {o.valid} passed schema validation, {o.matching_id} matched the requested ID and {o.chronological} had consistent dates. We did not match advisories to packages.",
        ),
        (
            "Missing rows can change the answer",
            f"We simulated 1,100 rows with 50% mean completeness. Removing half at random left {m.loc['Random', 'mean']:.1f}% in one seeded run. Removing the least complete half first raised the observed mean to {m.loc['Least complete first', 'mean']:.1f}%.",
            "Shading shows 95% percentile intervals from 2,000 bootstrap resamples of retained rows. Resampling cannot undo selective deletion. These intervals describe the retained sample only.",
            "The depth chart uses a separate fictional graph with an intentional visibility mask. Each node counts once at its shortest distance. The decline is a test case, not an estimate for npm or PyPI.",
        ),
    ]
    with PdfPages(
        dest / "SupplyLens.pdf",
        metadata={"Title": "SupplyLens | Metadata coverage", "Author": "Ankit Dash"},
    ) as pdf:
        for i, (title, intro, a, b) in enumerate(pages):
            fig = plt.figure(figsize=(8.5, 11))
            fig.text(
                0.08,
                0.945,
                "SUPPLYLENS    /    METADATA COVERAGE",
                fontsize=10,
                weight="bold",
                color=TEAL,
            )
            fig.text(0.92, 0.945, f"0{i + 1}   /   03", ha="right", color=TEAL)
            fig.text(0.08, 0.882, title, fontsize=22, weight="bold")

            def paragraph(y: float, txt: str, fig=fig) -> None:
                fig.text(0.08, y, textwrap.fill(txt, 91), va="top", fontsize=10.5, linespacing=1.4)

            paragraph(0.842, intro)
            for j, y in enumerate([0.56, 0.225]):
                draw(fig.add_axes([0.255, y, 0.635, 0.16]), 2 * i + j, t)
            paragraph(0.493, a)
            paragraph(0.145, b)
            fig.text(
                0.08,
                0.038,
                f"Ankit Dash    /    Data snapshot {stamp}    /    Methods and source manifests in the repository",
                size=9,
                color=TEAL,
            )
            pdf.savefig(fig)
            plt.close(fig)
