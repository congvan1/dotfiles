# Why Is My Machine Slow? Troubleshooting Guide

Follow **CPU → Memory → Swap and disk → Network → Processes**. Take at least two samples. For commands such as `vmstat` and `iostat` that start with a since-boot report, read the second and subsequent samples for current activity.

## Quick triage

| Check | Linux | macOS |
|---|---|---|
| Load and logical CPUs | `uptime`, `nproc` | `uptime`, `sysctl -n hw.ncpu` |
| Top processes | `top` or `htop` | `top -o cpu` or `htop` |
| Memory | `free -h` | `memory_pressure` |
| Swap | `swapon --show` | `sysctl vm.swapusage` |
| Disk space | `df -h` | `df -h` |

Compare load with the logical CPU count for context. On Linux, load includes runnable tasks and tasks in uninterruptible sleep, so high load can accompany I/O stalls even when CPU utilization is low.

## 1. CPU

### Linux

```bash
top                 # 1 for per-core, P for CPU sort, M for memory sort
vmstat 1 5          # r is the run queue
mpstat -P ALL 1 5   # sysstat
sar -u 1 5          # sysstat
```

| Field | Meaning | Interpretation |
|---|---|---|
| `us` | User CPU | High values point to application work |
| `sy` | System CPU | High values point to kernel work |
| `id` | Idle CPU | Sustained low idle with a run queue suggests CPU saturation |
| `wa` | I/O wait | Investigate storage latency or swap activity |
| `st` | Stolen CPU | Sustained values suggest hypervisor contention |

### macOS

```bash
top -o cpu
top -l 2 -s 1 | awk '/CPU usage/ && ++sample >= 2'
iostat -w 1 -c 5
sudo powermetrics --samplers cpu_power -i 1000 -n 5
```

Use `powermetrics` when investigating power or thermal behavior and privileged diagnostics are available.

## 2. Memory

### Linux

```bash
free -h
vmstat 1 5
sar -r 1 5
ps aux --sort=-%mem | head
```

Check `available` memory because Linux uses spare RAM for cache. Sustained nonzero `si` or `so` indicates active swap traffic.

### macOS

```bash
vm_stat -c 2 1
memory_pressure
sysctl vm.swapusage
ps aux -m | head
```

In interval mode, `vm_stat` starts with cumulative event counts, then reports changes per interval. Page inventory fields remain current counts. Use the reported page size or `pagesize` to convert pages to bytes.

```bash
vm_stat | awk -v page_size="$(pagesize)" '/Pages free/ {print "Free MiB:", $3 * page_size / 1048576}'
```

Look for recurring pageouts or swapouts, increasing compressor usage, and yellow or red memory pressure in Activity Monitor. Swap already allocated can reflect earlier pressure, so check current activity.

## 3. Swap and disk I/O

### Linux

```bash
iostat -xz 1 5      # sysstat
sudo iotop -o
df -h
df -i
```

### macOS

```bash
iostat -d -w 1 -c 5
sudo fs_usage -w -f filesys | head -50
df -h
```

Correlate sustained latency (`await` on Linux) with application stalls and the processes issuing I/O. High `%util` can help identify a busy device, but the number alone does not establish saturation on parallel storage. Check capacity and, on Linux, inodes. If disk traffic coincides with active swapping, investigate memory pressure first.

## 4. Network

### Linux

```bash
ss -tulpn
sar -n DEV 1 5
ping -c 5 8.8.8.8
```

### macOS

```bash
route -n get default
netstat -w 1 -c 5 -I en0
nettop -P -L 5 -s 1
ping -c 5 8.8.8.8
```

Replace `en0` with the active interface. Prefer a gateway or application endpoint relevant to the issue. A ping to an IP tests ICMP reachability and latency. Check DNS and application response times separately when they matter.

## 5. Process-level investigation

```bash
# Linux
ps aux --sort=-%cpu | head
pidstat 1 5

# macOS
ps aux -r | head
ps aux -m | head
```

Confirm the PID and workload before acting. With authorization, start with `kill -TERM <PID>` for a standalone process. Use `kill -KILL <PID>` as a last resort. For a systemd service, `sudo systemctl stop <service>` stops it now, while `sudo systemctl disable <service>` changes future startup behavior.

Zombie processes (`Z`) consume no CPU and retain a small process-table entry. Investigate the parent that has yet to reap them.

## 6. Common culprits

- Browsers with many tabs or heavy extensions
- Docker and VMs with large memory allocations
- Indexing processes such as `mds`, `mdworker`, `tracker`, or `updatedb`
- Kubernetes tooling, IDE language servers, and Node.js or Java workloads
- Cache services without a memory cap

For a Redis instance used as an evictable cache, an example configuration is:

```conf
maxmemory 512mb
maxmemory-policy allkeys-lru
```

Choose the cap to fit the workload. The policy can evict any key. Apply the change through the instance's normal configuration and service workflow when authorized.

## 7. macOS alternatives to sar

Use `vm_stat`, `iostat`, `top -l`, or `netstat -w` for local samples. `glances` and `btop` can provide an interactive view. Historical diagnosis needs prior collection, such as Prometheus with a host exporter that supports the required macOS metrics.

## 8. Decision flow

| Observation | Next check |
|---|---|
| High load with high user or system CPU | Sort by CPU and confirm the process in a fresh sample |
| High I/O wait or sustained disk latency | Identify the device and processes issuing I/O |
| Recurring pageouts or swap activity | Identify memory consumers and check pressure |
| Host resources look idle during a slowdown | Check network latency, DNS, disk capacity, or thermal behavior |
| Slowdown worsens over days | Compare process memory across timestamps and look for sustained growth |

## 9. Quick snapshot

Run [scripts/snapshot.sh](../scripts/snapshot.sh) from the skill directory. It samples local CPU, memory, swap, root filesystem capacity, and top processes. Use the earlier sections for disk latency and network follow-up.
