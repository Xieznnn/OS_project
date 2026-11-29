# CS340 Course Project - Reproducing LEBench (SOSP'19)

Reproduction of two claims from:

> Xiang (Jenny) Ren, Kirk Rodrigues, Luyuan Chen, et al.
> *An Analysis of Performance Evolution of Linux's Core Operations.* SOSP 2019.

- Paper: <https://www.eecg.toronto.edu/~stumm/Papers/Ren-sosp-19.pdf>
- Upstream benchmark: <https://github.com/LinuxPerfStudy/LEBench>
- Upstream experiment notes: <https://github.com/LinuxPerfStudy/LEBench/blob/master/EXPERIMENTS.md>

## 1. Claims under test

1. **Figure 1(a)**: with Linux 4.0 as the baseline, many core operations became
   slower in later kernels. Positive percentages mean slower than the baseline.
2. **Section 4.1.1 (KPTI, the Meltdown patch)**: kernel page-table isolation adds
   system-call latency. The paper reports roughly 22% averaged over all
   micro-benchmarks, roughly 59% for `read` and roughly 63% for `recv`.

Scope is reduced from the paper: it measures 41 kernels (3.0 to 4.20), we report
six kernels with three runs each. Application benchmarks (Redis, Apache, Nginx) are out of scope.

## 2. Environment

| Item | Value |
|---|---|
| Host machine | Alibaba Cloud ECS, Intel Xeon 6982P-C, 8 vCPU |
| Virtualisation | KVM (`systemd-detect-virt` reports `kvm`) |
| Guest OS | Ubuntu 20.04.6 LTS (Focal), glibc 2.31 (deviation D2: the paper used 16.04) |
| vCPU / RAM / disk | 8 vCPU, 15 GiB RAM, 40 GiB root disk |
| gcc | gcc (Ubuntu 9.4.0-1ubuntu1~20.04.2) 9.4.0 |
| Default kernel | 5.4.0-42-generic |
| Completed three-run kernel sets | 4.19.10-041910-generic, 4.20.13-042013-generic, 5.1.0-050100-generic, 5.2.0-050200-generic, 5.3.0-050300-generic, 5.4.0-42-generic |
| Pilot kernel | 5.4.0-216-generic (n=1) |
| Paper baseline | Linux 4.0; the 4.0.5 compatibility build produced no benchmark data on this instance |
| Meltdown / PTI | CPU reports `Not affected`; PTI is not enabled, so KPTI overhead cannot be measured on this hardware (deviation D6) |
| Upstream commit | see `docs/upstream-commit.txt` |

The paper's absolute times come from an HP DL160 G9 with a 2.40 GHz Xeon E5-2630 v3
and 128 GB DDR4. We report percentage changes relative to the baseline kernel
for the kernel-version comparison. The transparent huge pages (THP) experiment
compares `always` with `never` on the same kernel.

Claim 2 remains **inconclusive**. The THP experiment addresses the paper's
separate observation about huge-read latency in §4.2.3 (deviation D7).

Differences from the paper are tabulated in `docs/deviations.md`.

## 3. Dependencies

Debian/Ubuntu:

```bash
sudo apt update
sudo apt install -y build-essential git wget ca-certificates python3
```

Record `gcc --version`, `/etc/os-release` and `uname -r` into `results/env/`.

## 4. Reproducing a single measurement

Measurements run from the clone at `$LEBENCH_DIR`, not from the copy inside this
repository, so that the repository stays clean.

```bash
git clone https://github.com/LinuxPerfStudy/LEBench.git "$HOME/LEBench"
export LEBENCH_DIR="$HOME/LEBench/"
sudo -E bash scripts/run_one.sh
```

The script builds `TEST_DIR/OS_Eval`, sets the `performance` governor when
`cpufreq` is exposed, and runs `./TEST_DIR/OS_Eval 0 "$(uname -r)"`. It copies the
generated CSV to `$LEBENCH_DIR/results/raw/<kernel>/<timestamp>.csv`. Keep the trailing slash in `LEBENCH_DIR` because the benchmark appends its output filename directly. Copy each verified CSV to the corresponding path under this repository and retain the matching boot and benchmark log under `results/logs/`.

The pilot run on 5.4.0-216-generic took about 15 minutes; upstream notes expect
20 to 70 minutes per kernel. The first minute has no output because the program
calls `sleep(60)`.

Each formal kernel is measured **three times**, each run after a fresh boot into that
kernel. The 5.1.0, 5.2.0, and 5.3.0 tests use Ubuntu Mainline amd64 generic builds
with the matching image and modules packages. The boot ID, kernel release,
and benchmark output are recorded in the matching log for each raw CSV.

The 5.1.0 first-run log ends with a file collection error. LEBench wrote the
CSV beside the clone because the environment variable lacked a trailing slash.
The original CSV was recovered and all 42 metrics were verified against the
existing test set. Subsequent runs used a trailing slash.

## 5. Aggregating results

```bash
LEBENCH_DIR="$PWD" python3 scripts/summarize.py
```

This reads every `results/raw/<kernel>/*.csv`, keeps the `kbest:` values and writes
`results/summary.csv` with `test, kernel, n, mean_sec, stdev_sec`.

For the kernel-version comparison, calculate:

```text
change(%) = (mean kbest of this kernel - mean kbest of baseline) / mean kbest of baseline x 100
```

## 6. What we deliberately do not run

`sudo python run.py` from upstream is not used. It rewrites GRUB and runs
`grub-install --force` against `/dev/sda1`, which can destroy the boot loader of
the machine. We select kernels from the GRUB menu by hand and run `TEST_DIR/OS_Eval`
directly. This is recorded in `docs/deviations.md`.

## 7. Repository layout

```text
README.md
NOTICE.md
LICENSE-LEBench
LEBench/                 upstream snapshot, its own .git removed
docs/upstream-commit.txt
docs/deviations.md
scripts/run_one.sh
scripts/run_thp.sh
scripts/summarize.py
results/env/
results/raw/<kernel>/<timestamp>.csv
results/balanced-thp/    six timing pairs and two diagnostic logs
results/summary.csv
results/logs/
report/                  final English PDF
```

The `LEBench/` snapshot and `OS_Eval.c` are unmodified upstream; only `scripts/`,
`results/`, `report/` and the top-level documentation are written by this group.

`.gitignore` excludes the compiled binary, kernel `.deb` files, ISOs and disk
images. No file in this repository exceeds 50 MB.

## 8. Balanced THP follow-up

The original THP experiment ran all three `never` trials before all three
`always` trials. To test whether the huge-read effect persists with balanced
run order, we collected six pairs on the same ECS kernel with
[`scripts/run_thp.sh`](scripts/run_thp.sh). Each pair has one run in each mode.
Pairs 01, 03, and 05 ran `always` first. Pairs 02, 04, and 06 ran `never` first.

We also ran a separate diagnostic in each mode. During the `huge read` phase,
we sampled the benchmark process's `/proc/<pid>/smaps` and summed the
`AnonHugePages` values across its mappings. The diagnostic measures anonymous
huge-page use across the process. The paired CSVs provide the latency measurements.
[Linux 5.4 THP monitoring guide](https://www.kernel.org/doc/html/v5.4/admin-guide/mm/transhuge.html#monitoring-usage)

### Experiment outputs

- [Paired timing CSVs](results/balanced-thp/) contain 12 runs, one
  `pair-NN-always.csv` and one `pair-NN-never.csv` for each pair from 01 to 06.
- [`always` diagnostic log](results/balanced-thp/always-anonhugepages.txt) and
  [`never` diagnostic log](results/balanced-thp/never-anonhugepages.txt) contain
  the timestamped `AnonHugePages` samples in kB.

For each timing pair, read the `huge read` row labeled `kbest:` in both CSVs and
calculate `100 × (never / always − 1)`. Positive values mean higher latency
under `never`. Compare the six changes and their median, and check whether
the direction agrees across both run orders. Analyze these CSVs directly.
The summary command in §5 reads the original data under `results/raw/`.

## Results and figures

See the [results and analysis](report/results-analysis.md) for the paper comparison,
kernel trends, the KPTI verdict, and the original THP experiment.
It links the figures, data tables, and raw-run evidence. The later balanced
THP runs and diagnostic logs are linked in §8.
