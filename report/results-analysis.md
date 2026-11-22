# LEBench results and analysis

## Scope and measurement

We analyzed 18 formal Linux-version runs across six kernels and six THP runs on Linux 5.4.0-42. Each condition contributes three run-level K-best estimates per metric. The dataset contains 42 metric rows per run, including child-process measurements and reference tests. We report the mean and sample standard deviation across runs. Positive percentage changes indicate higher latency. The 5.4.0-216 pilot contributes one run and appears only in the full statistics and manifest. Its sample SD is undefined.

All data came from the group's Ubuntu 20.04.6 ECS instance. The paper used an Intel Xeon E5-2630 v3 bare-metal server, a different Ubuntu environment, and a historical sequence of Linux releases. The ECS measurements use the pinned [upstream benchmark revision](../docs/upstream-commit.txt) and the recorded [environment deviations](../docs/deviations.md). The [4.0.5 trial](../results/kernel-4.0.5/BUILD_NOTES.md) produced no measurements. The formal ECS baseline is **4.19.10**, the earliest version with three recorded runs.

## 1. Evolution of core-operation latency

![Figure 1. Change in mean latency relative to 4.19.10](figures/01-kernel-heatmap.png)

*Figure 1. Percentage change in each ECS metric relative to its 4.19.10 mean. Each column has three runs. Exact values are in [kernel-change.csv](tables/kernel-change.csv).*

![Figure 2. Selected kernel latencies](figures/02-kernel-latencies.png)

*Figure 2. Absolute latency in microseconds for six selected metrics. Dots are individual run-level estimates, diamonds are the mean, and whiskers are ± one sample SD. Each panel has its own vertical scale.*

| Kernel | Higher / tied / lower mean latency vs 4.19.10 | Median change across 42 metrics |
| --- | ---: | ---: |
| 4.20.13 | 29 / 1 / 12 | +2.38% |
| 5.1.0 | 33 / 0 / 9 | +3.04% |
| 5.2.0 | 34 / 0 / 8 | +4.03% |
| 5.3.0 | 25 / 1 / 16 | +0.51% |
| 5.4.0-42 | 25 / 0 / 17 | +1.13% |

*Table 1. Direction and median magnitude of changes in the full ECS metric set. These counts are descriptive and include ties at the recorded precision.*

Many ECS metrics are slower against the 4.19.10 baseline, with the highest median increase on 5.2.0. The trend is mixed and non-monotonic. For example, on 5.2.0, huge write rises by 46.68% and context switch by 32.43%, while small write falls by 16.00%. The direction is sensitive to the baseline. Replacing 4.19.10 with 4.20.13 changes the median comparison for 5.3.0 from +0.51% to −2.34% and for 5.4.0-42 from +1.13% to −1.71%.

### Paper versus ECS at the overlapping release series

Figure 1(a) in the paper reports changes relative to 4.0. To compare the shared 4.19→4.20 interval, we convert the paper's published integer percentages using `100 × [(100 + p4.20) / (100 + p4.19) − 1]`. The same ratio is computed directly from the ECS means for 4.19.10 and 4.20.13. The comparison uses the 21 individually reported metrics with corresponding ECS rows. It omits the paper's three grouped rows for mmap, send/recv, and big send/recv. The paper's rebased values are approximate because the printed cells are rounded. The environments, patch releases, and benchmark revisions differ. [Ren et al., Figure 1(a) and §3](https://www.eecg.toronto.edu/~stumm/Papers/Ren-sosp-19.pdf#page=2)

![Figure 3. Paper versus ECS at the overlapping release series](figures/03-paper-comparison.png)

*Figure 3. Paper and ECS changes for the 4.19→4.20 interval. Each connector spans the difference between the two estimates. See [all 21 comparisons](tables/paper-comparison.csv).*

| Metric | Paper 4.20 vs 4.19 | ECS 4.20.13 vs 4.19.10 | ECS minus paper |
| --- | ---: | ---: | ---: |
| Small munmap | +0.56% | +48.65% | +48.08 pp |
| Mid munmap | 0.00% | +22.73% | +22.73 pp |
| Mid write | 0.00% | +16.97% | +16.97 pp |
| Context switch | +1.94% | +17.43% | +15.49 pp |
| Small page fault | 0.00% | +15.06% | +15.06 pp |
| Big page fault | −3.64% | +9.00% | +12.64 pp |

*Table 2. Largest absolute gaps in Figure 3. Differences are calculated before rounding.*

The median absolute gap across the 21 comparisons is **4.26 percentage points**. ECS has 17 positive changes versus five in the rebased paper values. For the largest discrepancy, the ECS small-munmap mean increased from **0.566 ± 0.007 µs** to **0.841 ± 0.054 µs**, a difference of **0.275 µs**, about five times the larger sample SD. The paper's rounding alone is too small to account for the gap: integer rounding puts the rebased small-munmap change at approximately 0–1.13%. The three ECS runs substantiate the observed gap under these conditions. The study did not isolate the contribution of the different CPU, virtualization, build configuration or patch release to that gap.

**Claim verdict — partially supported for the reduced ECS comparison.** Later ECS kernels exhibit repeatable latency differences and many higher means against 4.19.10. The baseline sensitivity, the overlap discrepancies and the missing 4.0 measurements limit inference about the original long-run trend.

## 2. KPTI overhead

| Metric | Paper, KPTI overhead | ECS, KPTI overhead |
| --- | ---: | --- |
| Across the paper's microbenchmarks | +22% | Unmeasured |
| Read | +59% | Unmeasured |
| Receive | +63% | Unmeasured |

*Table 3. Paper reference effects from §4.1.1. ECS lacks paired KPTI-on and KPTI-off measurements. [Ren et al., §4.1.1 and Figure 3](https://www.eecg.utoronto.edu/~stumm/Papers/Ren-sosp-19.pdf#page=7)*

**Claim verdict — inconclusive.** The group recorded the ECS CPU's Meltdown status as “Not affected.” The runs contain no matched KPTI intervention and cannot estimate its effect. Cross-kernel read and receive differences in Figure 2 combine changes in kernel versions and configurations. The THP experiment below evaluates a separate mechanism.

## 3. Extension: runtime transparent huge pages

We tested whether changing the THP policy on the same 5.4.0-42 guest changes latency on memory-intensive workloads. We compared `always` and `never` using the same LEBench revision and three runs per mode. Each run has an environment file recording the requested and actual setting. The relative effect is `100 × (mean_never / mean_always − 1)`. The group ran the three `never` tests before the three `always` tests.

![Figure 4. THP effect across all metrics](figures/04-thp-change.png)

*Figure 4. Relative change across all 42 metrics when using THP `never` instead of `always`. Positive values indicate slower performance with THP disabled.*

![Figure 5. Absolute latency for selected THP metrics](figures/05-thp-latencies.png)

*Figure 5. Individual observations and mean ± sample SD for six selected metrics. Each mode has three runs.*

| Metric | Always, mean ± SD (µs) | Never, mean ± SD (µs) | Never vs always |
| --- | ---: | ---: | ---: |
| Huge read | 5655.076 ± 318.872 | 11127.297 ± 2246.760 | +96.77% |
| Huge write | 5458.097 ± 136.621 | 6654.637 ± 2301.382 | +21.92% |
| Big munmap | 70.704 ± 1.722 | 65.964 ± 1.523 | −6.70% |
| Big read | 314.534 ± 16.919 | 309.743 ± 24.435 | −1.52% |
| Huge page fault | 1.304 ± 0.012 | 1.299 ± 0.010 | −0.36% |
| Small read | 0.237 ± 0.002 | 0.234 ± 0.005 | −1.27% |

*Table 4. Selected THP results. Changes use unrounded means. All values are in [latency-statistics.csv](tables/latency-statistics.csv) and [thp-change.csv](tables/thp-change.csv).*

**Extension verdict — supports the direction of the paper's large-read observation on this guest.** The paper reports up to 83% higher huge-read latency with THP disabled (§4.2.3). ECS huge-read latency was **96.77% higher**, a gap of about **13.77 percentage points** and **5.472 ms** between the ECS mode means. This is a directional comparison across different kernels and hardware. All three ECS `never` huge-read observations exceed all three `always` observations. Across the full suite, 22 means rose, 16 fell and four tied. The median metric change was only +0.04%. Huge-write has high run-to-run variation with THP disabled, and the small read differences are of similar size to the observed SDs. Fixed run order, three repeats, and absent per-process huge-page allocation counters limit causal interpretation. We measured the runtime policy and latency, with no direct measurement of page sizes for each test. [Ren et al., §4.2.3](https://www.eecg.utoronto.ca/~stumm/Papers/Ren-sosp-19.pdf#page=10)

## Evidence and regeneration

The [run manifest](tables/run-manifest.csv) lists each raw CSV and any recorded run log or environment file. Blank fields indicate unavailable per-run evidence. The [full table](tables/latency-statistics.csv) contains all conditions with means and sample SDs in microseconds. The nine 5.1–5.3 logs include distinct boot IDs within each kernel. Earlier formal sets retain raw CSVs and condition-level environment files. THP retains mode records for every run. The Linux 5.1.0 first run's output collection error and recovery are documented in the [README](../README.md).

From the repository root, with Python 3 and Matplotlib 3.11.2 installed:

```bash
python scripts/plot_results.py
```

The script reads the committed raw CSVs and regenerates the tables plus PDF and PNG versions of Figures 1–5. The [repository summary](../results/summary.csv) uses seconds and retains the upstream test names. Figure 2's `context siwtch` is the upstream label for context switch.

AI assistance was used to generate and validate the analysis script, figures, tables, and report text. Experimental measurements are from the committed LEBench runs.
