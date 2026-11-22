"""Regenerate LEBench figures and data tables from the committed raw runs."""

import csv
import statistics
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import TwoSlopeNorm


ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "report"
FORMAL = {
    "4.19.10-041910-generic": "4.19.10",
    "4.20.13-042013-generic": "4.20.13",
    "5.1.0-050100-generic": "5.1.0",
    "5.2.0-050200-generic": "5.2.0",
    "5.3.0-050300-generic": "5.3.0",
    "5.4.0-42-generic": "5.4.0-42",
}
PILOT = "5.4.0-216-generic"
ALWAYS = "5.4.0-42-generic-thp-always"
NEVER = "5.4.0-42-generic-thp-never"
BASELINE = next(iter(FORMAL))
PAPER_TARGET = "4.20.13-042013-generic"
# Ren et al., Figure 1(a), printed 4.19 and 4.20 columns (% relative to 4.0).
# The paper's grouped mmap and send/recv rows have no one-to-one counterpart.
PAPER = {
    "context siwtch": (55, 58),
    "small read": (103, 99),
    "mid read": (16, 16),
    "big read": (76, 74),
    "small write": (51, 50),
    "mid write": (2, 2),
    "big write": (0, -1),
    "small munmap": (77, 78),
    "mid munmap": (68, 68),
    "big munmap": (-16, -14),
    "fork": (0, 2),
    "big fork": (48, 42),
    "thr create": (85, 83),
    "select": (114, 109),
    "poll": (146, 136),
    "epoll": (127, 124),
    "select big": (117, 121),
    "poll big": (120, 115),
    "epoll big": (131, 131),
    "small page fault": (46, 46),
    "big page fault": (10, 6),
}


def read_runs(condition, count):
    paths = sorted((ROOT / "results/raw" / condition).glob("*.csv"))
    if len(paths) != count:
        raise ValueError(f"{condition}: expected {count} runs, found {len(paths)}")
    runs = []
    for path in paths:
        values = {}
        for line in path.read_text(encoding="utf-8").splitlines():
            if "kbest:" in line:
                label, raw = line.split("kbest:", 1)
                label = label.strip()
                value = float(raw.strip().strip(","))
                if label in values or not 0 < value < float("inf"):
                    raise ValueError(f"Invalid metric {label} in {path}")
                values[label] = value
        runs.append((path, values))
    return runs


def change(target, baseline):
    return 100 * (target / baseline - 1)


def display_name(test):
    return {"context siwtch": "context switch"}.get(test, test).replace("    Child", " (child)")


def table(name, header, rows):
    with (REPORT / "tables" / name).open("w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(header)
        writer.writerows(rows)


def save(figure, name):
    for extension in ("pdf", "png"):
        figure.savefig(REPORT / "figures" / f"{name}.{extension}", dpi=180)
    plt.close(figure)


def paper_comparison(relative):
    rows = []
    for test, (paper_old, paper_new) in PAPER.items():
        paper_change = change(100 + paper_new, 100 + paper_old)
        ours = relative[PAPER_TARGET, test]
        rows.append((test, paper_old, paper_new, paper_change, ours, ours - paper_change))
    table("paper-comparison.csv",
          ("test", "paper_4_19_vs_4_0_pct", "paper_4_20_vs_4_0_pct",
           "paper_4_20_vs_4_19_pct", "ours_4_20_vs_4_19_pct", "ours_minus_paper_pp"),
          ((test, old, new, f"{paper:.6f}", f"{ours:.6f}", f"{gap:.6f}")
           for test, old, new, paper, ours, gap in rows))
    rows.sort(key=lambda row: row[-1])
    figure, axis = plt.subplots(figsize=(8.5, 8), layout="constrained")
    for index, (_, _, _, paper, ours, _) in enumerate(rows):
        axis.plot([paper, ours], [index, index], color="#c5cfd6", zorder=1)
    indexes = range(len(rows))
    axis.scatter([row[3] for row in rows], indexes, color="#1f6888", label="Paper, rebased")
    axis.scatter([row[4] for row in rows], indexes, color="#b64f39", label="ECS", marker="D")
    axis.set_yticks(indexes, [display_name(row[0]) for row in rows])
    axis.axvline(0, color="#29333a", linewidth=0.8)
    axis.grid(axis="x", alpha=0.23)
    axis.legend()
    axis.set_title("Paper versus ECS: 4.19 to 4.20\n21 individually reported metrics")
    axis.set_xlabel("Change in mean latency relative to 4.19 (%)")
    save(figure, "03-paper-comparison")


def latency_panels(name, title, conditions, tests, data):
    figure, axes = plt.subplots(2, 3, figsize=(11, 6), layout="constrained")
    figure.suptitle(title)
    figure.supxlabel("Dots: runs. Whiskers: mean ± sample SD. Each panel has its own scale.")
    for axis, test in zip(axes.flat, tests):
        bounds = []
        for index, (condition, _) in enumerate(conditions):
            values = [row[test] * 1e6 for _, row in data[condition]]
            mean, sd = statistics.mean(values), statistics.stdev(values)
            bounds.extend([*values, mean - sd, mean + sd])
            axis.scatter([index - 0.11, index, index + 0.11], values,
                         color="#6c9aad", alpha=0.8, s=19)
            axis.errorbar(index, mean, yerr=sd,
                          fmt="D", color="#163e56", markersize=4, capsize=3)
        axis.set_xticks(range(len(conditions)), [label for _, label in conditions],
                        rotation=30 if len(conditions) > 2 else 0)
        axis.set_title(display_name(test))
        axis.set_ylabel("Latency (µs)")
        low, high = min(bounds), max(bounds)
        padding = max((high - low) * 0.13, high * 0.01)
        axis.set_ylim(max(0, low - padding), high + padding)
        axis.grid(axis="y", alpha=0.23)
    save(figure, name)


def main():
    for folder in ("figures", "tables"):
        (REPORT / folder).mkdir(parents=True, exist_ok=True)
    data = {condition: read_runs(condition, 3) for condition in (*FORMAL, ALWAYS, NEVER)}
    data[PILOT] = read_runs(PILOT, 1)
    tests = sorted(data[BASELINE][0][1])
    if len(tests) != 42 or any(
        set(values) != set(tests) for runs in data.values() for _, values in runs
    ):
        raise ValueError("Expected the same 42 metrics in every CSV")

    means = {}
    summaries = []
    manifest = []
    for condition, runs in data.items():
        for path, _ in runs:
            log = ROOT / "results/logs" / f"{condition}-{path.stem}.log"
            env = path.with_suffix(".env.txt")
            if not env.exists():
                env = path.parent / "env.txt"
            manifest.append((condition, path.stem, path.relative_to(ROOT).as_posix(),
                             log.relative_to(ROOT).as_posix() if log.exists() else "",
                             env.relative_to(ROOT).as_posix() if env.exists() else ""))
        for test in tests:
            values = [row[test] for _, row in runs]
            mean = statistics.mean(values)
            means[condition, test] = mean
            sd = f"{statistics.stdev(values) * 1e6:.6f}" if len(values) > 1 else ""
            summaries.append((condition, test, len(values), f"{mean * 1e6:.6f}", sd))
    table("run-manifest.csv", ("condition", "run", "raw_csv", "run_log", "environment"), manifest)
    table("latency-statistics.csv", ("condition", "test", "n", "mean_us", "sample_sd_us"), summaries)

    relative = {
        (condition, test): change(means[condition, test], means[BASELINE, test])
        for condition in FORMAL for test in tests
    }
    table("kernel-change.csv", ("kernel", "test", "change_pct_vs_4_19_10"),
          ((condition, test, f"{value:.6f}") for (condition, test), value in relative.items()))
    matrix = [[relative[condition, test] for condition in FORMAL] for test in tests]
    scale = max(abs(value) for row in matrix for value in row)
    figure, axis = plt.subplots(figsize=(8.1, 12.5), layout="constrained")
    plot = axis.imshow(matrix, aspect="auto", cmap="RdBu_r",
                       norm=TwoSlopeNorm(vmin=-scale, vcenter=0, vmax=scale))
    axis.set_xticks(range(len(FORMAL)), list(FORMAL.values()))
    axis.set_yticks(range(len(tests)), [display_name(test) for test in tests])
    axis.tick_params(length=0, labelsize=8)
    axis.set_title("Kernel latency relative to 4.19.10\n42 metrics · three runs per kernel", pad=14)
    for row, values in enumerate(matrix):
        for column, value in enumerate(values):
            axis.text(column, row, f"{value:+.1f}", ha="center", va="center", fontsize=6.8,
                      color="white" if abs(value) > scale * 0.55 else "#182630")
    figure.colorbar(plot, ax=axis, shrink=0.65, label="Change in mean latency (%)")
    save(figure, "01-kernel-heatmap")
    paper_comparison(relative)

    latency_panels("02-kernel-latencies", "Selected kernel latencies",
                   list(FORMAL.items()), ["small read", "recv", "big read", "big munmap",
                                          "context siwtch", "fork"], data)
    thp = sorted((change(means[NEVER, test], means[ALWAYS, test]), test) for test in tests)
    table("thp-change.csv", ("test", "change_pct_never_vs_always"),
          ((test, f"{value:.6f}") for value, test in thp))
    figure, axis = plt.subplots(figsize=(8, 10.6), layout="constrained")
    values, names = zip(*thp)
    axis.barh(range(len(names)), values, color=["#347d99" if x < 0 else "#bc5240" for x in values])
    axis.set_yticks(range(len(names)), [display_name(test) for test in names])
    axis.tick_params(axis="y", labelsize=8)
    axis.axvline(0, color="#29333a", linewidth=0.8)
    axis.grid(axis="x", alpha=0.23)
    axis.set_title("Turning off transparent huge pages on Linux 5.4.0-42")
    axis.set_xlabel("Change in mean latency, never vs always (%)")
    save(figure, "04-thp-change")
    latency_panels("05-thp-latencies", "Selected latencies under each THP mode",
                   [(ALWAYS, "always"), (NEVER, "never")],
                   ["huge read", "big read", "huge page fault", "big munmap",
                    "huge write", "small read"], data)


if __name__ == "__main__":
    main()
