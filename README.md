# Prisk-System

**Prisk-System** (`v2.1.0`) is a read-only local Git branch risk review and static change auditing tool purpose-built for **Django & Django REST Framework (DRF)** repositories.

Given any committed `base...head` three-dot diff in a local Git repository, Prisk extracts Python AST structural evidence, resolves repository-local DRF/Django base class hierarchies automatically with **zero configuration**, evaluates **36 tri-state rules** (`Hit` / `NotFound` / `Unanalyzed`), applies **Gatekeeper** risk elevation, and presents reproducible human-review priority reports via CLI (`prisk check`), FastAPI (`/api/v1`), or a four-module interactive Web Workbench (`prisk serve`).

> **Scope & Safety**: Scores and rule hits represent **heuristic manual-review priority**, not confirmed defects or bug probabilities. Prisk is strictly read-only on target repositories — it never runs `checkout`, `fetch`, `merge`, `pull`, or modifies your working tree, and only inspects committed Git snapshots.

---

## Key Capabilities

- **Four-Module Self-Explaining Web Workbench (`v2.1.0`)**: Walks reviewers naturally from **System Intro** (real report preview & 4-step pipeline) → **Rule Knowledge Base** (all 36 active rules searchable by domain, severity, lifecycle, Gatekeeper flag, and keyword, with diff examples, checklists, standards references, and limitations) → **Scoring Model & Policy** (exponential saturation curve, deduplicated hit breakdown, Gatekeeper dual-case comparison, non-destructive preset preview, and sandbox calculator) → **Code Review Workbench** (layered `Unanalyzed` coverage summary, folded technical diagnostics, independent diff scrolling, inline risk annotations, `1/N` evidence stepping, and showcase cases `#4188` / `#2890` / `#3757` / `#5992`).
- **Zero-Config DRF Base Resolution**: Automatically traces custom repo-local base classes across files (`ModelViewSet`, `GenericAPIView`, `generics.*`, `ModelSerializer`, `HyperlinkedModelSerializer`, `Model`, etc.) using static import & `__init__.py` re-export resolution — no repo-specific hardcoding and no guesswork by class-name suffix. Optional `.prisk.toml` or `pyproject.toml [tool.prisk]` overrides are available if your project inherits from third-party installed packages.
- **36 Tri-State Rules across 6 Domains**: Every enabled rule returns an explicit outcome — `Hit` (actionable code/diff evidence), `NotFound` (applicable context established and cleanly scanned), or `Unanalyzed` (layered in the UI between *not applicable* `context_not_established` and genuine *static analysis boundaries*; never disguised as "safe"). Rules cover `api` (6), `auth` (7), `data` (8), `config` (2), `code` (12), and `workflow` (1), with **3 Gatekeeper rules** that elevate priority to `high` on destructive migrations or explicit DRF auth downgrades.
- **4 Distinct DRF Review Presets & Exponential Saturation Scoring**: Switch between `balanced` (36 rules), `security_focus` (18 rules), `release_migration` (16 rules), and `daily_review` (20 rules). Scoring uses the denominator-invariant exponential saturation model (`exp_saturation_v1`, anchor `k=12`) so scores remain comparable across full and subset presets, backed by deterministic `config.snapshot.v2` SHA-256 digests and a 3-tier partial rerun cache (`full_run` / `rules_rerun` / `rescore_only`).
- **3-Minute Developer Experience**: Run `prisk check main..HEAD` in your terminal or CI pipeline (exit codes `0` pass / `1` gate failed / `2` error), or launch `prisk serve --with-frontend --open` to explore **36 built-in curated DRF demo sample PRs** (from NetBox, DefectDojo, and InvenTree) or audit any local Git repository interactively.

---

## 3-Minute Quick Start

### Prerequisites

- **Python 3.12+** and [`uv`](https://docs.astral.sh/uv/)
- **Node.js 20+** and `npm` (for the interactive Web Workbench)
- **Git**

### 1. Install Dependencies

Python uses a single managed virtual environment inside `backend/.venv`:

```powershell
uv sync --project backend --locked
npm --prefix frontend ci
```

To also run FastAPI contract tests (requires `httpx`):

```powershell
uv sync --project backend --locked --extra dev
```

### 2. Audit a Local Branch or Run a CI Gate (`prisk check`)

Run from inside any local Django/DRF Git repository (or pass `--repo <path>`):

```powershell
# Default balanced preset (36 rules, fails with exit code 1 on high risk / Gatekeeper)
uv run --project backend prisk check main..HEAD --repo /path/to/your-drf-repo

# Focused security review with Markdown report export
uv run --project backend prisk check main..HEAD --repo /path/to/your-drf-repo `
  --preset security_focus --format markdown --output audit.md

# Strict CI gate in JSON format (exit 0 = pass, 1 = gate failed, 2 = runtime error)
uv run --project backend prisk check main..HEAD --repo /path/to/your-drf-repo `
  --preset release_migration --fail-on medium --max-score 50 --format json
```

### 3. Launch the Interactive Web Workbench (`prisk serve`)

Start the FastAPI backend (`127.0.0.1:8765`) and Next.js workbench (`localhost:3000`) together and open your browser automatically:

```powershell
uv run --project backend prisk serve --with-frontend --open
```

- **Web Workbench**: <http://localhost:3000> — start at **System Intro** (`/?view=intro`), explore the **Rule Knowledge Base** (`/?view=kb`), inspect the **Scoring Model & Policy** (`/?view=scoring`), or jump into the **Code Review Workbench** (`/?view=workbench`) with **36 curated DRF demo sample PRs** (NetBox / DefectDojo / InvenTree) or any local Git repository path.
- **API-only mode**: `uv run --project backend prisk serve` (interactive OpenAPI docs at <http://127.0.0.1:8765/docs>, health check at `/api/v1/health`).

---

## Review Presets & Scoring

Prisk maps deduplicated hit weights (`earned_points`) onto a 0–100 priority scale using `min(100, round(100 * (1 - exp(-earned_points / 12))))` (`exp_saturation_v1`, `k=12`):

| Preset | Rules Enabled | Thresholds (`med / high`) | Parameter Overrides | Config Digest | Focus |
| :--- | :---: | :---: | :--- | :---: | :--- |
| `balanced` *(default)* | `36 / 36` | `30 / 65` | `max_depth=4`, `min_length=8` | `fbac90834798a647` | Comprehensive DRF contract, auth, migration, and code-health review |
| `security_focus` | `18 / 36` | `25 / 55` | `max_depth=4`, `min_length=6` | `1b07a11a578cd126` | Auth/CSRF/permissions, DRF/CORS settings, raw SQL, RCE/TLS/secrets |
| `release_migration` | `16 / 36` | `30 / 60` | `max_depth=4`, `min_length=8` | `7fa145da8c573a60` | Destructive/irreversible migrations, lock constraints, API/URL compatibility |
| `daily_review` | `20 / 36` | `35 / 65` | `max_depth=3`, `min_length=8` | `91adc855f7f30d9e` | Code structure, exception hygiene, HTTP timeouts, test gaps, common DRF pitfalls |

**Gatekeeper rules** (when enabled and triggered, elevate `risk_level` to `high` regardless of score; statistical score remains unchanged):
- `data.django_destructive_migration` (`DeleteModel` / `RemoveField`)
- `auth.drf_permission_policy_downgrade` (`AllowAny` or empty `permission_classes` on views or `@action`)
- `config.drf_global_settings_weakened` (global `REST_FRAMEWORK["DEFAULT_PERMISSION_CLASSES"]` downgrade)

See the auto-generated [DRF Rules Reference Manual](docs/rules/README.md) (synced directly from `RuleSpec`) for the full 36-rule catalog, triggers, weights, and limitations.

---

## Optional Project Configuration (`.prisk.toml`)

Most projects need **zero configuration** — repo-local base classes are traced statically out of the box. Only when inheriting from **third-party installed packages** (outside your repository tree) or using non-standard source roots, add an optional `.prisk.toml` (or `[tool.prisk.framework]` in `pyproject.toml`):

```toml
# .prisk.toml (completely optional)
[framework]
max_depth = 6
source_roots = ["src", "backend"]

[framework.base_mappings]
VendorModelViewSet = "ModelViewSet"
ThirdPartyModelSerializer = "ModelSerializer"
ExternalBaseModel = "Model"
```

Discovery order: `--project-config <path>` → workspace `.prisk.toml` → workspace `pyproject.toml [tool.prisk]` → target `head` commit `.prisk.toml` → target `head` commit `pyproject.toml [tool.prisk]` → zero-config default.

---

## API & Architecture Overview

```text
Local Git repo + base/head
  -> Three-dot Diff (domain/diff, prisk.diff.v2)
  -> Python AST + Zero-Config Base Resolution (domain/ast, prisk.structure.v2)
  -> 3-Tier Snapshot Cache (services/analysis_cache: full_run / rules_rerun / rescore_only)
  -> 36 Tri-State Rules via RuleRegistry (domain/rules, prisk.rules.v2)
  -> exp_saturation_v1 Scorer + Gatekeeper + config.snapshot.v2 (domain/scoring)
  -> CLI (prisk check) | FastAPI /api/v1 | 4-Module Next.js Workbench | Markdown & JSON Reports
```

FastAPI `/api/v1` endpoints (**13 endpoints**, unified error envelope `{"error": {"code", "message", "status", "details"}}`, schema at `/docs`):

```text
GET    /api/v1/health                         GET    /api/v1/samples
GET    /api/v1/cache/stats                    GET    /api/v1/samples/{pr_number}
DELETE /api/v1/cache                          POST   /api/v1/samples/{pr_number}/analyze
GET    /api/v1/config/presets                 POST   /api/v1/projects/load
GET    /api/v1/rules/catalog                  GET    /api/v1/projects/{project_id}/branches
GET    /api/v1/rules/{rule_id}                POST   /api/v1/analysis/branches
                                              POST   /api/v1/reports/export
```

---

## Empirical Validation vs. Demo Sample Bundle

The interactive demo bundle and the frozen formal empirical evaluation are **separate assets**:

- **Closed-Set Golden Benchmark**: `118 / 118` end-to-end Git diff test cases passing across all 36 active rules (`prisk.cli.eval_cli golden-bench`).
- **Formal Empirical Evaluation (240 isolated PRs, frozen in `v2.0.0`)**: Validated on **240 isolated real-world PRs** (`240 / 240 ok`, zero crashes) across `netbox-community/netbox`, `DefectDojo/django-DefectDojo`, and `inventree/InvenTree` ([`docs/evaluation/formal-v2.0/`](docs/evaluation/formal-v2.0/README.md)):
  - Zero-config cross-file resolution automatically traced **415** custom repo-local classes, cutting unresolved classes (`unlisted`) by **39.9%** and `missing_framework_context` rule gaps by **24.2%** in controlled A/B ablation;
  - **34 / 36** active rules are empirically `validated` on real open-source slices; the remaining **2** zero-occurrence rules (`auth.drf_throttle_bypassed`, `code.tls_verification_disabled`) remain honestly marked `implemented` with 0 false positives across 240 PRs and full golden-benchmark coverage.
- **Built-in Demo Sample Bundle (36 curated PRs, refreshed in `v2.1.0`)**: [`backend/data/samples/drf-samples.jsonl.gz`](backend/data/samples/README.md) ships 36 curated PRs (`12` per repo) solely for reproducible interactive walkthroughs and UI demos (`#4188`, `#2890`, `#3757`, `#5992`).
- **Explicit Boundaries**:
  - Analyzes committed local Git snapshots only (no uncommitted working-tree diff, no `clone`/`fetch`);
  - Deterministic static AST/diff analysis with bounded repo-local inheritance tracking — no cross-function taint/dataflow analysis, no `site-packages` scanning, and no class-name suffix guessing (unknown contexts degrade cleanly to `Unanalyzed`);
  - Output scores and levels assist human review triage and do not represent defect probability or runtime vulnerability proof.

---

## Repository Layout

```text
Prisk-System/
├─ backend/                 Python 3.12+ backend (FastAPI + Pydantic v2 + Uvicorn)
│  ├─ prisk/
│  │  ├─ domain/            Pure domain layer (zero outer imports): diff / ast / rules / scoring
│  │  ├─ services/          Orchestration, 3-tier snapshot cache, project & sample services
│  │  ├─ adapters/          Read-only Git client, TOML project config, JSONL store, FastAPI /api/v1
│  │  ├─ evaluation/        Decoupled offline evaluation & golden benchmark
│  │  └─ cli/               Developer CLI (prisk check / prisk serve) & offline eval_cli
│  ├─ data/                 Single-source rule-registry.json & 36 curated DRF demo sample PRs
│  ├─ scripts/              OpenAPI exporter & RuleSpec rules manual generator
│  └─ tests/                Layered domain / services / api / cli / evaluation test suites
├─ frontend/                Next.js + React + Tailwind v4 four-module workbench
│  ├─ src/                  AppShell, intro, rules KB, scoring model & code review workbench
│  ├─ scripts/              OpenAPI type drift check & golden-case diff example exporter
│  └─ tests/                Node unit tests for rule browser, scoring model & workbench insights
├─ docs/                    Engineering docs, generated DRF rules manual, schemas & frozen archives
└─ AGENTS.md                Engineering collaboration rules & workspace boundaries
```

## Development & Verification Commands

```powershell
backend/.venv/Scripts/python.exe backend/scripts/generate_rules_manual.py --check
backend/.venv/Scripts/python.exe backend/scripts/export_openapi.py --check
backend/.venv/Scripts/python.exe -m unittest discover -s backend/tests -t backend
$env:PYTHONPATH = "backend"; backend/.venv/Scripts/python.exe -m prisk.cli.eval_cli golden-bench
node --test frontend/tests/rule-browser.test.mjs frontend/tests/scoring-model.test.mjs frontend/tests/workbench-insights.test.mjs
npm --prefix frontend run check:types
npm --prefix frontend run lint
npm --prefix frontend run typecheck
npm --prefix frontend run build
git diff --check
```

## Documentation

Engineering documentation under `docs/` is maintained in Chinese alongside the Chinese rule metadata:

- [DRF Rules Reference Manual (`docs/rules/README.md`)](docs/rules/README.md) — auto-generated from `RuleSpec` & `PRESETS`
- [Architecture Guide (`docs/architecture.md`)](docs/architecture.md) — layered architecture, `/api/v1` contracts & 4-module frontend workbench
- [Local Operations & CLI Handbook (`docs/operations.md`)](docs/operations.md) — setup, `prisk serve`, `prisk check`, `.prisk.toml` & demo walkthrough
- [Django / DRF Base Resolution Spec (`docs/rules/known-framework-bases.md`)](docs/rules/known-framework-bases.md)
- [Documentation Index (`docs/README.md`)](docs/README.md) · [Target Blueprint (`docs/blueprint.md`)](docs/blueprint.md) · [v2.1.0 Frozen Archive (`docs/versions/v2.1.0/README.md`)](docs/versions/v2.1.0/README.md)
