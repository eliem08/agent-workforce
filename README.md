<!-- sell-kit:start -->
# Agent Workforce

[![CI](https://github.com/eliem08/agent-workforce/actions/workflows/ci.yml/badge.svg)](https://github.com/eliem08/agent-workforce/actions/workflows/ci.yml)

> **Onboard, review and offboard your digital workers.**

**Who it's for:** Ops and finance leaders managing fleets of AI agents.

**The problem:** Companies run dozens of agents with no record of who owns them, what they cost, whether they're any good or what to revoke when they're retired.

**What you get:** Onboarding gates, monthly performance reviews, budget reporting by cost centre, and offboarding plans that list every credential to revoke, loaded in bulk from your inventory and billing exports.

## Quickstart

Customers receive a release archive with the wheel and the examples. Python 3.10+ and no other dependencies.

```bash
pip install agent_workforce-0.1.0-py3-none-any.whl
agent-workforce hire support-bot --role support --manager dana --cost-center cx --monthly-budget 500 --store workforce.json
agent-workforce checklist support-bot --done identity_created --store workforce.json
agent-workforce credential support-bot zendesk-api-key --store workforce.json
```

## Web app and API

Every command is also a JSON API endpoint and a browser form, served by the built-in web app.

```bash
agent-workforce-web --port 8000          # then open http://127.0.0.1:8000
agent-workforce-web keys create --label "first customer"   # prints an API key (stored hashed)
docker build -t agent-workforce . && docker run -p 8000:8000 -e API_KEYS=sk_... -v agent-workforce-data:/data agent-workforce
```

Every API call needs `Authorization: Bearer <key>` once any key exists; a server on a public address refuses to start without one. Calls are rate-limited per key (60/min, `--rate`) and metered: `agent-workforce-web usage` prints calls per key for billing.

Endpoints: `POST /api/demo`, `POST /api/review`, `POST /api/hire`, `POST /api/import`, `POST /api/checklist`, `POST /api/credential`, `POST /api/activate`, `POST /api/spend`, `POST /api/monthly-review`, `POST /api/offboard`, `POST /api/roster`, `POST /api/report`, plus `GET /healthz` and `GET /api/spec` (machine-readable field list).
Files are sent as `{"name": ..., "content": ...}`, folders as `{"files": [...]}` or a base64 zip.

## Deploy and sell

[![Deploy to Render](https://render.com/images/deploy-to-render-button.svg)](https://render.com/deploy?repo=https://github.com/eliem08/agent-workforce)

`render.yaml` (one click, above) and `fly.toml` (`fly launch --copy-config`) both run the Dockerfile with a persistent `/data` volume and a `/healthz` check.
To sell self-serve, set four variables and point a Stripe webhook at `https://<your-host>/billing/webhook` (events `checkout.session.completed` and `customer.subscription.deleted`):

| Variable | Example |
|---|---|
| `STRIPE_SECRET_KEY` | `sk_live_...` |
| `STRIPE_WEBHOOK_SECRET` | `whsec_...` |
| `STRIPE_PRICES` | `team=price_123,business=price_456` |
| `PUBLIC_URL` | `https://agent-workforce.example.com` |
| `PLAN_QUOTAS` (optional) | `team=10000,business=250000` successful calls per key per month |

Buyers pick a plan on `/pricing`, pay on Stripe Checkout and see their API key once on the success page. Cancelling the subscription revokes the key. A selling server always requires a key.

## Pricing

Monthly plans start with a 14-day free trial. Prices in USD, billed monthly unless noted.

| Plan | Price | Includes |
|---|---|---|
| **Team** | $79 per month | Up to 25 agents; Onboarding gates and reviews; Budget reports |
| **Business** | $349 per month | Up to 250 agents; Offboarding plans; Cost-centre reporting |
| **Enterprise** | $1,500 per month | Unlimited agents; CSV import of agents, spend and credentials; Self-hosted deployment; SLA |

To start a trial or buy a plan, [request access](https://github.com/eliem08/agent-workforce/issues/new?title=Agent%20Workforce%20trial&labels=sales).

Plan note: every plan runs the same software, and every API key unlocks all of it. Monthly call volumes are
enforced when `PLAN_QUOTAS` is set (see Deploy and sell); seat and agent limits are licence terms the code does
not enforce. Support, SLA and done-for-you items are services.

## Licence

Proprietary. Copyright (c) 2026 eliem08. All rights reserved. Use requires a paid plan or an active trial; see [LICENSE](LICENSE).
<!-- sell-kit:end -->

## What it does

- **Org records**: agent, role, human manager, cost centre, monthly budget,
  start date, status (`onboarding → probation → active → pip → offboarded`)
- **Onboarding** checklists per role (identity, scopes, budget, runbook,
  escalation contact, eval suite) — can't activate until complete
- **Performance reviews** from metrics: tasks completed, success rate, cost per
  task, escalation rate, incidents → rating (exceeds / meets / below / unacceptable)
  and recommended action (expand scope, keep, PIP, offboard)
- **Offboarding**: generates revocation + handover plan — credentials to revoke,
  owned artefacts transferred to the manager, logs archived, final cost report
- **Workforce report**: headcount and spend by cost centre / manager, budget overruns
- **Bulk import from CSV** instead of typing: `import agents` (an inventory or HR sheet), `import spend` (a
  monthly billing export from your LLM provider or cloud) and `import credentials`. Every row is checked first, and
  one bad row refuses the whole file and names its line. Re-running is safe: agents update in place, and spend sets
  each agent's month to the file's total, so the same export imported twice is not counted twice.

## Quickstart

```bash
pip install -e .
agent-workforce demo
agent-workforce import agents examples/agents.csv     # agent_id, role, manager, cost_center, monthly_budget
agent-workforce import spend examples/spend.csv       # agent_id, month, cost
agent-workforce report --month 2026-11
```

## Import agents from Okta or Microsoft Entra

```bash
agent-workforce import agents okta-users.csv --from okta --match bot --manager ops@acme.com --monthly-budget 300
agent-workforce import agents entra-users.csv --from entra --match agent --monthly-budget 250
```

- **What it reads:** the user CSV each identity provider exports. Account id, title, manager, cost center or
  department, and created date are mapped to the agents import. Header names are matched without regard to case
  or spacing; examples are in `examples/okta-users.csv` and `examples/entra-users.csv`.
- **Disabled accounts are left out:** Okta `DEPROVISIONED` or `SUSPENDED`, Entra `accountEnabled` False. They
  are counted in the output.
- **`--match`** keeps only accounts whose id or name contains the text, since exports list people too.
- **Gaps are filled:** exports rarely carry a manager or a budget, so `--manager` and `--monthly-budget` fill
  them. A row still missing a manager or cost center stops the whole import and is named.
- **Same rules as the CSV import:** one bad row changes nothing, and running it again updates instead of
  duplicating.
- **Not yet tested live:** the column names come from each provider's documented export, not a real tenant.

## Roadmap

- Sync credentials with agentwarden (auto-revoke on offboard)
- Pull metrics from agent-tracer automatically for monthly reviews
- "Agent org chart" UI and approval workflows for new hires

## Development

Zero runtime dependencies; Python 3.10+.

```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
python -m unittest discover -s tests -t .           # unit + CLI smoke tests
ruff check . && ruff format --check .               # lint + format
```

```
agent_workforce/core.py       domain logic (pure, importable, fully tested)
agent_workforce/__main__.py   CLI (`agent-workforce ...` / `python -m agent_workforce ...`)
tests/                unit tests + generated CLI smoke tests
```

CI runs lint and tests on Ubuntu and Windows across Python 3.10, 3.12 and 3.13.
Design, data model, trade-offs and production path: **[ARCHITECTURE.md](ARCHITECTURE.md)**.

Part of the [agent-economy](https://github.com/eliem08/agent-economy) portfolio (idea #27).
