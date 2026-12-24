# VNPT AI Platform Center topology

Paths below are relative to the workspace root. The repo host is `scm-ai.vnpt.vn` and this project's group is `vnptai1/ai-platform-center/mlops-devops-ai`.

## Repository map

| Environment | Workload source | GitOps control repo | Kubernetes context |
| --- | --- | --- | --- |
| dev | `applications/dev/devopsic` | `gitops/dev/gitopsdevcluster` | `vnpt-dev` |
| prd | `applications/prd/ai-ioc` for AI IOC | `gitops/prd/gitopsproduction` | `vnpt-prd` |
| stg | No checkout observed | No checkout observed | Verify before use |

In both GitOps repos, Application `root` renders the Helm chart `argocd-config/app-in-apps`. Child Applications and ApplicationSets live under `templates/application/<group>/` and AppProjects under `templates/project/`. Platform workloads commonly live under `system/`.

The Argo CD self-management Application is `templates/application/admin/application-argocd.yaml` relative to the root chart. The prd checkout points to `argo-cd-5.34.6` on `main`; the dev checkout points to `argo-cd-9.1.3` at `HEAD`. Other Argo CD chart directories are present. Read the Application's `spec.source.path` before choosing a values file. On prd, the Helm release observed was `argo-cd` in namespace `argocd`; the API server was Kubernetes v1.23.7.

## AI IOC

- Dev Application templates under `templates/application/data-agent/` point to individual Helm charts at `applications/dev/devopsic/helm-chart-vnpt/data-agent/ai-ioc/<app>`.
- Prd `templates/application/data-agent/applicationset-ai-ioc.yaml` creates six Applications in project `prd-ai-ioc`, targeting `data-agent`. The Git generator scans `apps/*/overlays/prd` on `main` of the AI IOC repo.
- App directories: `ai-ioc-fe`, `authorization-service`, `ioc-dashboard-knowledge-mcp`, `ioc-dashboard-query-mcp`, `ioc-ds-api`, `ioc-service`.
- In the prd workload repo, apps combine `apps/<app>/base/values.yaml` with `apps/<app>/overlays/prd/values.yaml`, using the shared local `charts/app-template` chart. The chart was pinned to 3.7.3 for Kubernetes 1.23 compatibility. Check the checked-out chart before changing schema-dependent values.
- Namespace `data-agent` is shared. The prd GitOps checkout has `templates/namespace-data-agent.yaml` for the root Application to manage it. Check live ownership before adding a second Namespace manifest.
- Render a prd overlay with `kustomize build --enable-helm --load-restrictor LoadRestrictionsNone --helm-kube-version 1.23.7 apps/<app>/overlays/prd` when its inputs are permitted. For overlays referencing credential manifests, use allowed inputs or fixtures and avoid dumping rendered Secret values.
- The ApplicationSet selects `kustomize-enable-helm`. In the prd Argo CD chart, its command belongs under `configs.cm.configManagementPlugins` in `argo-cd-5.34.6/values.yaml`; native `kustomize.buildOptions` configures a separate render path. Helm-render the root chart before manually applying an ApplicationSet template that uses Helm escaping.

## Dragonfly prd

| Application | Source in prd GitOps repo | Destination |
| --- | --- | --- |
| `dragonfly-operator` | `system/dragonfly-operator` | `dragonfly-operator-system` |
| `dragonfly-ai-ioc` | `system/dragonfly-ai-ioc/overlays/prd` | `data-agent` |

The prd operator watches `data-agent`. Establish the operator and CRD before syncing the instance. Inspect operator reconcile logs if a Dragonfly object is synced but has no StatefulSet. Avoid setting operator-managed labels such as `app.kubernetes.io/part-of` under `spec.labels`. If a pod exits on a minimum-memory check, compare the selected I/O thread count with its pod memory budget and inspect `--proactor_threads` in the instance manifest.

The dev Dragonfly operator Application is under `templates/application/devops-tools/`, targeting the `devops-tools` namespace. Verify AI IOC's configured Redis host before assuming it uses either Dragonfly instance.
