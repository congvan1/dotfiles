---
name: machine-performance
description: Diagnose slow or unresponsive Linux and macOS machines using CPU, memory, swap, disk I/O, network, and process metrics. Use for high load, sluggish apps, stalls, or slowdowns that worsen over time.
---

# Diagnose a slow machine

Identify the OS and capture samples while the slowdown is happening. Ask when it started and what workload triggers it if that context is missing. For intermittent symptoms, compare a baseline with a sample from a slow period.

Run [scripts/snapshot.sh](scripts/snapshot.sh) for local, read-only triage, or interpret measurements supplied by the user. Use the [troubleshooting guide](references/troubleshooting-guide.md) for platform-specific follow-up commands and interpretation.

1. **CPU** — Compare load with available logical CPUs, then inspect utilization and the run queue.
2. **Memory** — Check available memory or memory pressure, then look for active pageouts or swap traffic.
3. **Swap and disk** — Check capacity and I/O latency. Correlate disk activity with swapping.
4. **Network** — Check the active interface and test latency to a destination relevant to the symptom.
5. **Processes** — Attribute the constrained resource to a process or service with a fresh sample.

Use at least two samples for interval measurements. When the first report contains cumulative counters or averages since boot, use the second and subsequent reports for current rates. Keep point-in-time gauges distinct from counters.

Report the likely bottleneck, the readings that support it, and a targeted next check if the evidence is inconclusive. Keep diagnosis read-only unless the user authorizes remediation. Process termination, service changes, and restarts require that authorization.
