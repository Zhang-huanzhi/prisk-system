# Prisk-System

**Prisk-System** (`v2.2.0`) is a read-only local Git branch risk review and static change auditing tool for **Python backend repositories** — covering both **Django / Django REST Framework (DRF)** and modern **FastAPI full-stack** ecosystems (**FastAPI + Pydantic / `pydantic-settings` + SQLAlchemy + Alembic**).

Given any committed `base...head` three-dot diff in a local Git repository, Prisk extracts Python AST structural evidence, auto-detects the repository's technology stack from dependency manifests (with monorepo support up to depth 2), resolves repo-local class hierarchies automatically with **zero configuration**, evaluates **57 tri-state rules across 8 modular Rule Packs** (`Hit` / `NotFound` / `Unanalyzed`), applies **Gatekeeper** risk elevation, and presents reproducible human-review priority reports via CLI (`prisk check`), FastAPI (`/api/v1`), or a five-module interactive Web Workbench (`prisk serve`).

> **Scope & Safety**: Scores and rule hits represent **heuristic manual-review priority**, not confirmed defects or bug probabilities. Prisk is strictly read-only on target repositories — it never runs `checkout`, `fetch`, `merge`, `pull`, or modifies your working tree, and only inspects committed Git snapshots.

---

## Key Capabilities

- **Five-Module Self-Explaining Web Workbench (`v2.2.0`)**: Walks reviewers from **System Intro** (real report preview & 4-step pipeline) → **Rule Knowledge Base** (all 57 active rules searchable across 8 Rule Packs, 6 domains, quality attributes, breaking impact, severity, lifecycle, and Gatekeeper flag, with structured CWE/OWASP/doc references) → **Scoring Model & Policy** (3-tab progressive disclosure: exponential saturation curve, interactive sandbox, Gatekeeper comparison, and preset preview) → **Empirical Validation** (4-tab evidence dashboard covering 183/183 golden tests, 480 isolated public PRs across DRF & FastAPI, blind held-out validation, and a 57-rule validation matrix) → **Code Review Workbench** (Gatekeeper-first evidence stepping, scope-aggregated deep control flow triage, stack-activation transparency, independent diff scrolling, and 48 built-in dual-stack showcase PRs).
- **Three-Axis Taxonomy & `PackManifest` Plugin Architecture**: Rules are organized orthogonally by **Risk Semantics** (`domain` + `quality_attr` + `breaking_impact`), **Tech Ownership** (`language` + `pack` + `requires`), and **Execution Policy** (`severity` + `gatekeeper` + `params`). Adding new framework packs (`fastapi`, `pydantic`, `sqlalchemy`, `alembic`) requires **zero modifications** to the core engine, stack detector, preset selector, or gatekeeper runner.
- **Zero-Config Stack Detection & Base Class Resolution**: Automatically inspects committed manifests (`pyproject.toml`, `requirements*.txt`, `Pipfile`, `setup.cfg` at repo root and subdirectories up to depth 2, with `import_markers` fallback) to activate only applicable Rule Packs — non-applicable packs are reported under `excluded_by_stack` (never falsely counted as `Unanalyzed`), while uncovered third-party libraries are honestly disclosed in `detected_unsupported_deps`. Repo-local custom subclasses of Django, DRF, Pydantic (`BaseModel` / `BaseSettings`), and SQLAlchemy (`DeclarativeBase` / `declarative_base()`) are traced statically across files without repo-specific hardcoding.
- **57 Tri-State Rules across 8 Packs & 6 Domains**: Every enabled rule returns an explicit outcome — `Hit` (actionable code/diff evidence), `NotFound` (applicable context established and cleanly scanned), or `Unanalyzed` (layered in the UI between *not applicable* `context_not_established` and genuine *static analysis boundaries*). Active packs: `python` (12), `workflow` (1), `django` (12), `drf` (11), `fastapi` (7), `pydantic` (5), `sqlalchemy` (5), `alembic` (4), with **5 Gatekeeper rules** (`52 validated / 5 implemented`).
- **4 Declarative Review Presets & `config.snapshot.v3`**: Switch between `balanced`, `security_focus`, `release_migration`, and `daily_review` — automatically scoped to your project's `active_packs`. Scoring uses the denominator-invariant exponential saturation model (`exp_saturation_v1`, anchor `k=12`) backed by forward-stable `config.snapshot.v3` SHA-256 digests (preserving exact `v2.1.0` `legacy_v2_digest` compatibility for DRF presets) and a 3-tier partial rerun cache (`full_run` / `rules_rerun` / `rescore_only`).
- **3-Minute Developer Experience**: Run `prisk check main..HEAD` in your terminal or CI pipeline (exit codes `0` pass / `1` gate failed / `2` error), or launch `prisk serve --with-frontend --open` to explore **48 built-in dual-stack curated sample PRs** (36 Django/DRF + 12 Apache-2.0 FastAPI) or audit any local Git repository interactively.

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

Run from inside any local Django/DRF or FastAPI Git repository (or pass `--repo <path>`):

```powershell
# Zero-config stack auto-detection + balanced preset (fails with exit code 1 on high risk / Gatekeeper)
uv run --project backend prisk check main..HEAD --repo /path/to/your-python-repo

# Focused security review with Markdown report export
uv run --project backend prisk check main..HEAD --repo /path/to/your-python-repo `
  --preset security_focus --format markdown --output audit.md

# Explicit Rule Pack override + strict CI gate in JSON format (exit 0 = pass, 1 = gate failed, 2 = error)
uv run --project backend prisk check main..HEAD --repo /path/to/your-fastapi-repo `
  --pack fastapi --pack pydantic --pack sqlalchemy --pack alembic `
  --preset release_migration --fail-on medium --max-score 50 --format json
```

### 3. Launch the Interactive Web Workbench (`prisk serve`)

Start the FastAPI backend (`127.0.0.1:8765`) and Next.js workbench (`localhost:3000`) together and open your browser automatically:

```powershell
uv run --project backend prisk serve --with-frontend --open
```

- **Web Workbench**: <http://localhost:3000> — start at **System Intro** (`/?view=intro`), explore the **Rule Knowledge Base** (`/?view=kb`), inspect **Scoring Model & Policy** (`/?view=scoring`), review **Empirical Validation** (`/?view=evaluation`), or jump into the **Code Review Workbench** (`/?view=workbench`) with **48 curated dual-stack sample PRs** (NetBox / DefectDojo / InvenTree / Netflix Dispatch / Polar) or any local Git repository path.
- **API-only mode**: `uv run --project backend prisk serve` (interactive OpenAPI docs at <http://127.0.0.1:8765/docs>, health check at `/api/v1/health`).

---

## Review Presets & Scoring

Prisk maps deduplicated hit weights (`earned_points`) onto a 0–100 priority scale using `min(100, round(100 * (1 - exp(-earned_points / 12))))` (`exp_saturation_v1`, `k=12`). Presets select rules declaratively within the repository's `active_packs`:

| Preset | Thresholds (`med / high`) | Parameter Overrides | DRF 4 Packs (`36`) | FastAPI 6 Packs (`34`) | All 8 Packs (`57`) | Focus |
| :--- | :---: | :--- | :---: | :---: | :---: | :--- |
| `balanced` *(default)* | `30 / 65` | `max_depth=4`, `min_length=8` | `36` (`a009894310afb40c`) | `34` (`df6bd1c2ee1483a0`) | `57` (`3c88e1a572d041ed`) | All active rules in detected stack packs; comprehensive default CI gate |
| `security_focus` | `25 / 55` | `max_depth=4`, `min_length=6` | `18` (`842bd56ba9108e37`) | `13` (`ef6360f784c6458e`) | `25` (`f91e1d4ac684645d`) | Security quality attribute, auth/CSRF/CORS/settings, raw SQL, secrets & RCE |
| `release_migration` | `30 / 60` | `max_depth=4`, `min_length=8` | `16` (`22e8de7f400786bb`) | `16` (`009452011a8fe3f1`) | `32` (`c0b0ff208b928a7e`) | Destructive/irreversible migrations, lock constraints, API/schema breaking changes |
| `daily_review` | `35 / 65` | `max_depth=3`, `min_length=8` | `20` (`999b5a93e0f71549`) | `14` (`bc2c3cb395528800`) | `21` (`5a4d594404a3d2b5`) | Code health, exception hygiene, timeouts, test gaps & high-frequency pitfalls |

**Gatekeeper rules (5)** (when enabled and triggered, elevate `risk_level` to `high` regardless of score; statistical score remains unchanged):
- `data.django_destructive_migration` (`DeleteModel` / `RemoveField`)
- `auth.drf_permission_policy_downgrade` (`AllowAny` or empty `permission_classes` on views or `@action`)
- `config.drf_global_settings_weakened` (global `REST_FRAMEWORK["DEFAULT_PERMISSION_CLASSES"]` downgrade)
- `auth.fastapi_auth_dependency_removed` (auth/permission/CSRF `Depends(...)` / `Security(...)` removed or downgraded to optional)
- `data.alembic_destructive_migration` (`op.drop_table` / `op.drop_column` inside `upgrade()`)

See the auto-generated [Rules Reference Manual](docs/rules/README.md) (synced directly from `RuleSpec`, `PackRegistry` & `PRESETS`) for the full 8-pack, 57-rule catalog, triggers, weights, and limitations.

---

## Optional Project Configuration (`.prisk.toml`)

Most projects need **zero configuration** — dependencies and repo-local base classes are detected statically out of the box. Only when overriding detected Rule Packs, inheriting from **third-party installed packages**, or using non-standard source roots, add an optional `.prisk.toml` (or `[tool.prisk]` in `pyproject.toml`):

```toml
# .prisk.toml (completely optional)
[packs]
enabled = ["fastapi", "pydantic", "sqlalchemy", "alembic"]

[framework]
max_depth = 6
source_roots = ["src", "backend", "server"]

[framework.base_mappings]
VendorModelViewSet = "ModelViewSet"
ThirdPartyModelSerializer = "ModelSerializer"
ExternalBaseModel = "Model"
ExternalSchema = "BaseModel"
```

Discovery order: `--project-config <path>` → workspace `.prisk.toml` → workspace `pyproject.toml [tool.prisk]` → target `head` commit `.prisk.toml` → target `head` commit `pyproject.toml [tool.prisk]` → zero-config default.

---

## API & Architecture Overview

```text
Local Git repo + base/head
  -> Three-dot Diff (domain/diff, prisk.diff.v2)
  -> Python AST + Zero-Config Base Resolution (domain/ast, prisk.structure.v2)
  -> Zero-Config Stack Detection (domain/rules/core/stack_detector, L1-L5 priority)
  -> 3-Tier Snapshot Cache (services/analysis_cache: full_run / rules_rerun / rescore_only)
  -> 8 Rule Packs / 57 Tri-State Rules via PackRegistry + RuleRegistry (domain/rules, prisk.rules.v2)
  -> Declarative PresetSelector + exp_saturation_v1 + GatekeeperHook + config.snapshot.v3 (domain/scoring)
  -> CLI (prisk check) | FastAPI /api/v1 (13 endpoints) | 5-Module Next.js Workbench | Markdown & JSON Reports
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

The interactive demo bundle, public empirical evaluations, and isolated dogfooding case study are **physically separated assets**:

- **Closed-Set Golden Benchmark**: `183 / 183` end-to-end Git diff test cases passing (`100%`) across all 57 active rules and 8 Rule Packs (`prisk.cli.eval_cli golden-bench`), with DRF `118 / 118` zero drift.
- **Formal DRF Empirical Evaluation (`formal-v2.0`, 240 isolated PRs, frozen in `v2.0.0`)**: Validated on **240 isolated PRs** (`240 / 240 ok`) across `netbox-community/netbox`, `DefectDojo/django-DefectDojo`, and `inventree/InvenTree` ([`docs/evaluation/formal-v2.0/`](docs/evaluation/formal-v2.0/README.md)); zero-config resolution traced **415** custom repo-local classes and reduced `missing_framework_context` gaps by **24.2%**.
- **Formal FastAPI Empirical Evaluation (`formal-v2.2`, 240 isolated PRs + 120 blind held-out, frozen in `v2.2.0`)**: Validated on **240 isolated PRs** (`240 / 240 ok`) across `Netflix/dispatch` (60), `polarsource/polar` (60), and `mealie-recipes/mealie` (120 zero-intervention held-out blind evaluation) ([`docs/evaluation/formal-v2.2/`](docs/evaluation/formal-v2.2/README.md)):
  - **240 / 240** zero-config 6-Pack detection, **0** Django/DRF misactivations, **240 / 240** four-layer status conservation, and **2.9%** static boundary rate;
  - **52 / 57** active rules are empirically `validated` on real open-source slices (`34/36` DRF+general + `18/21` FastAPI ecosystem); the remaining **5** rare high-risk rules remain honestly marked `implemented` with 0 false positives across 480 public PRs and 100% golden-benchmark coverage;
  - Isolated monorepo dogfooding on `Zhang-huanzhi/EiheiZone` (30 commits, `backend/pyproject.toml`) is archived separately under `formal-v2.2/dogfooding/` without mixing into public statistics.
- **Built-in Demo Sample Bundle (48 curated dual-stack PRs)**: [`backend/data/samples/drf-samples.jsonl.gz`](backend/data/samples/README.md) ships **48 curated PRs** (36 Django/DRF + 12 Apache-2.0 FastAPI from `Netflix/dispatch` and `polarsource/polar`) solely for reproducible interactive demos (`#4188`, `#2800`, `#2890`, `#2989`, `#2913`, `#5992`).
- **Explicit Boundaries**:
  - Analyzes committed local Git snapshots only (no uncommitted working-tree diff, no `clone`/`fetch`);
  - Deterministic local AST/diff analysis — no cross-function taint/dataflow tracking, no cross-file `Depends` call-graph solving, and no class-name suffix guessing (unknown contexts degrade cleanly to `Unanalyzed`);
  - Output scores and levels assist human review triage and do not represent defect probability or runtime vulnerability proof.

---

## Repository Layout

```text
Prisk-System/
├─ backend/                 Python 3.12+ backend (FastAPI + Pydantic v2 + Uvicorn)
│  ├─ prisk/
│  │  ├─ domain/            Pure domain layer (zero outer imports):
│  │  │  ├─ diff/           Three-dot Diff & path classification (prisk.diff.v2)
│  │  │  ├─ ast/            Python AST & zero-config multi-framework base resolution (prisk.structure.v2)
│  │  │  ├─ rules/core/     Framework-agnostic kernel: engine / registry / pack_registry / stack_detector
│  │  │  ├─ rules/packs/    8 Rule Packs: python / workflow / django / drf / fastapi / pydantic / sqlalchemy / alembic
│  │  │  └─ scoring/        Declarative PresetSelector, exp_saturation_v1, GatekeeperHook & config.snapshot.v3
│  │  ├─ services/          Orchestration, 3-tier snapshot cache, project & dual-stack sample services
│  │  ├─ adapters/          Read-only Git client, TOML project config, JSONL store, FastAPI /api/v1
│  │  ├─ evaluation/        Decoupled offline evaluation (v2-report / v22-report) & 183-case golden benchmark
│  │  └─ cli/               Developer CLI (prisk check / prisk serve) & offline eval_cli
│  ├─ data/                 Single-source rule-registry.json (v2) & 48 curated dual-stack demo sample PRs
│  ├─ scripts/              OpenAPI exporter & multi-pack RuleSpec rules manual generator
│  └─ tests/                Layered domain / services / api / cli / evaluation test suites
├─ frontend/                Next.js + React + Tailwind v4 five-module workbench
│  ├─ src/                  AppShell, intro, rules KB, scoring model, empirical validation & code review workbench
│  ├─ scripts/              OpenAPI type drift check, rule example exporter & evaluation snapshot exporter
│  └─ tests/                Node unit tests for rule browser, scoring model, workbench insights & evaluation view
├─ docs/                    Engineering docs, generated rules manual, schemas, evaluations & frozen archives
└─ AGENTS.md                Engineering collaboration rules & workspace boundaries
```

## Development & Verification Commands

```powershell
backend/.venv/Scripts/python.exe backend/scripts/generate_rules_manual.py --check
backend/.venv/Scripts/python.exe backend/scripts/export_openapi.py --check
backend/.venv/Scripts/python.exe frontend/scripts/export_evaluation_summary.py --check
backend/.venv/Scripts/python.exe -m unittest discover -s backend/tests -t backend
node --test frontend/tests/rule-browser.test.mjs frontend/tests/scoring-model.test.mjs frontend/tests/workbench-insights.test.mjs frontend/tests/evaluation-view.test.mjs
npm --prefix frontend run check:types
npm --prefix frontend run lint
npm --prefix frontend run typecheck
npm --prefix frontend run build
git diff --check
```

## Documentation

Engineering documentation under `docs/` is maintained in Chinese alongside the Chinese rule metadata:

- [Rules Reference Manual (`docs/rules/README.md`)](docs/rules/README.md) — auto-generated from `RuleSpec`, `PackRegistry` & `PRESETS`
- [Architecture Guide (`docs/architecture.md`)](docs/architecture.md) — layered plugin architecture, `/api/v1` contracts & 5-module frontend workbench
- [Local Operations & CLI Handbook (`docs/operations.md`)](docs/operations.md) — setup, `prisk serve`, `prisk check`, `.prisk.toml` & demo walkthrough
- [Framework Base Resolution Spec (`docs/rules/known-framework-bases.md`)](docs/rules/known-framework-bases.md)
- [Documentation Index (`docs/README.md`)](docs/README.md) · [Target Blueprint (`docs/blueprint.md`)](docs/blueprint.md) · [v2.2.0 Frozen Archive (`docs/versions/v2.2.0/README.md`)](docs/versions/v2.2.0/README.md)
