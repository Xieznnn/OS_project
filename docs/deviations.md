# Deviations from the paper

Four columns: item, what the paper did, what we did, why.

| Item | Paper | Ours | Reason |
|---|---|---|---|
| Machine (D1) | HP DL160 G9, Xeon E5-2630 v3 @2.40 GHz, 128 GB DDR4, bare metal | Alibaba Cloud ECS, Intel Xeon 6982P-C, 8 vCPU, 15 GiB, `systemd-detect-virt` = kvm | The course's VirtualBox lab machine was not available to us; a KVM cloud instance is the same class of virtualisation, and the machine is disposable if a kernel bricks it |
| User space (D2) | Ubuntu 16.04.6 LTS, glibc 2.23 | Ubuntu 20.04.6 LTS (Focal), glibc 2.31, gcc 9.4.0 | The provider no longer offers 16.04 images. LEBench measures kernel time, so glibc only changes the syscall wrapper cost; the effect is small but not zero |
| Kernel count (D3) | 41 kernels, 3.0 to 4.20 | Three-run sets on 4.19.10, 4.20.13, 5.1.0, 5.2.0, 5.3.0 and 5.4.0-42; one pilot on 5.4.0-216 | Course allows a reduced scope; 41 x 3 runs is not feasible before the deadline |
| Baseline (D4) | Linux 4.0 | 4.0.5 compatibility build produced no data; the oldest kernel with three verified runs is 4.19.10 | The one-time 4.0.5 boot was followed by SSH timeouts and a return to 5.4.0-42. No 4.0.5 startup log was recovered, so the precise failure is undetermined |
| Kernel selection (D5) | `run.py` reboots and switches kernels automatically | manual GRUB selection or `grub-reboot` for a one-time test boot; check `uname -r` before running `TEST_DIR/OS_Eval` | `run.py` runs `grub-install --force` against `/dev/sda1` and can destroy the boot loader |
| Meltdown / PTI (D6) | Xeon E5-2630 v3, affected by Meltdown; the paper isolated PTI by rebuilding without `CONFIG_PAGE_TABLE_ISOLATION` | `meltdown: Not affected` on this CPU, so PTI is not enabled at all; `nopti` has no effect | There is no KPTI overhead to measure on this hardware. Claim 2 is reported as inconclusive and this deviation explains why |
| Extension (D7) | rebuild with the isolated feature turned off | transparent huge pages switched at run time, `always` vs `never` | D6 removes the KPTI experiment; THP is one of the 11 causes the paper lists and is a single runtime switch here |
| CPU frequency (D8) | fixed 2.40 GHz | `cpufreq` not exposed inside the VM | Frequency is decided by the hypervisor and cannot be pinned |
| Measurement noise (D9) | dedicated bare metal | shared vCPU cloud instance | Neighbouring load can perturb microsecond measurements; every kernel is measured 3 times and reported as mean + stdev |
