---
name: devops-vnpt
description: Navigate and troubleshoot VNPT AI Platform Center GitOps and Kubernetes in mlops-devops-ai. Use for VNPT dev/prd repository ownership, Argo CD source and sync chains, AI IOC overlays, or the Dragonfly operator and instance.
---

# VNPT DevOps

Workspace root: `/Users/van/work/clients/vnpt/ai-platform-center/mlops-devops-ai`.

Read [repository and cluster topology](references/topology.md) to locate the owning repo, Argo CD Application, chart, and namespace before editing. The reference describes inspected checkouts and observed cluster versions. Recheck the live Application source and sync revision when debugging drift. Keep local, committed, pushed, and live state distinct.

Use `dev`, `stg`, and `prd` in new environment paths. Confirm the target context before cluster work. Use the user's current authorization for production mutations and follow the active credential-file instructions. Keep passwords, tokens, and private keys out of this skill, commands shown to users, and diffs.
