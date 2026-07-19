# Diagram X — agent instructions

This project generates **self-contained interactive HTML diagrams** — "Mermaid on
steroids". One `.html` file = one diagram: zero external dependencies, works
offline in any browser. Each diagram supports **multiple scenarios**, **step
playback** (play / stop / next / previous), node & edge highlighting with
per-step explanations in a side panel, pan/zoom, deep links (`#/scenario/step`),
and click-to-inspect components.

You (the agent) are the generator. The user describes a system or flow; you
produce the diagram.

## Workflow

### 1. Understand the ask

Identify: the system/flow, the audience, and what each scenario should teach.

### 2. Brainstorm OR build — decide explicitly

- **Build immediately** when the request is concrete: clear actors/components,
  a main flow, and at least one alternate or failure flow are identifiable.
- **Brainstorm first** when the request is vague. Ask 3–6 focused questions,
  then propose the scenario list for confirmation before building. Good questions:
  - Which 1–4 scenarios matter (happy path, failure/retry, edge case, security, scale)?
  - Which components must appear? Real tech names (Kafka, Postgres, Stripe…)?
  - Audience and depth per step (exec summary vs engineer detail)?
  - Anything to emphasize: latency, cost, data consistency, security boundaries?

### 3. Author the spec

Write `diagrams/<slug>.spec.json` (schema below). The `.spec.json` is the
**source of truth** — keep it next to the built `.html`. To change a diagram
later: edit the spec, rebuild, revalidate. Never hand-edit a built `.html`.

### 4. Build

```bash
python3 tools/build.py templates/diagram-template.html diagrams/<slug>.spec.json diagrams/<slug>.html
```

### 5. Validate

```bash
python3 tools/validate.py diagrams/<slug>.html   # must exit 0; fix errors, heed warnings
```

For a quick visual check you may headless-screenshot (macOS):
`"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --headless=new --window-size=1600,950 --screenshot=/tmp/x.png "file://$PWD/diagrams/<slug>.html#/0/2"`

### 6. Deliver

Report the file path and scenarios in 2–3 lines. Suggest `open diagrams/<slug>.html`.
Do **not** paste the HTML into chat.

## Hard rules

- **Self-contained**: never reference external URLs — no CDNs, fonts, images, or
  scripts. Everything lives in the one file.
- Spec must be valid JSON (no comments, no trailing commas).
- `desc` fields may contain simple inline HTML (`<b>`, `<i>`, `<code>`) — nothing else.
- Keep diagrams readable: 8–14 nodes, 5–9 steps per scenario, ≤4 scenarios.

## Spec schema

```jsonc
{
  "meta": {
    "title": "Order Processing Platform",      // required
    "subtitle": "microservices · event-driven", // shown under title
    "description": "..."                        // shown in panel on overview (HTML ok)
  },
  "config": {
    "stepDuration": 3000,                       // ms per step during play (default 2800)
    "theme": "light"                            // "light" (default) or "dark"
  },
  "groups": [                                   // optional dashed containers
    { "id": "vpc", "label": "AWS VPC · prod", "x": 215, "y": 110, "w": 1120, "h": 545 }
  ],
  "nodes": [
    {
      "id": "orders",                            // unique, required
      "label": "Order Service",                  // ≤ 24 chars
      "sub": "saga orchestrator",                // ≤ 32 chars, optional
      "kind": "service",                         // see kind table (default: service)
      "x": 470, "y": 380,                        // top-left position, required
      "w": 172, "h": 64,                         // optional, these are the defaults
      "desc": "Shown in panel when node is clicked. HTML ok.",
      "icon": "db", "color": "#60a5fa"           // optional overrides (rarely needed)
    }
  ],
  "edges": [
    {
      "id": "e9",                                // unique (auto "e0","e1",… if omitted — set explicit ids)
      "from": "orders", "to": "kafka",           // node ids, required
      "label": "OrderCreated",                   // optional
      "kind": "async",                           // "async" = permanently dashed; omit for sync
      "via": [[700, 775], [300, 775]]            // optional waypoints for routing around things
    }
  ],
  "scenarios": [
    {
      "id": "happy", "title": "Happy path",
      "description": "Shown in panel when the scenario is selected. HTML ok.",
      "steps": [
        {
          "title": "Payment authorization",       // required, short
          "desc": "What happens + why + what next. 1–3 sentences. HTML ok.",
          "nodes": ["orders", "payments"],        // highlighted nodes
          "edges": ["e7", "e8"],                  // highlighted + animated edges
          "duration": 4000                        // optional per-step ms override
        }
      ]
    }
  ]
}
```

A step with neither `nodes` nor `edges` shows the whole diagram undimmed — use
sparingly (e.g. a summary step). `via` waypoints are the escape hatch for edges
that would otherwise cross nodes (route around the bottom/side).

## Node kinds (icon + color built in)

| kind | use for | kind | use for |
|---|---|---|---|
| `user` | person/actor | `llm` | language model, reranker, composer |
| `browser` | web UI | `agent` | agent, orchestrator |
| `mobile` | mobile app | `auth` | auth, guardrails, security |
| `api` | REST/GraphQL endpoint | `search` | web search, search engine |
| `gateway` | API gateway, LB, proxy | `db` | database, vector store |
| `service` | microservice (default) | `cache` | Redis, semantic cache |
| `function` | lambda, serverless | `queue` | message queue |
| `cloud` | cloud service/region | `stream` | Kafka, event stream |
| `storage` | S3, blob, files | `doc` | document, file |
| `email` | notification, email | `monitor` | observability, metrics |
| `external` | 3rd-party API, globe | `k8s` | Kubernetes, container platform |

## Layout guide

- Canvas is free-form; a 1300×860 world fits most diagrams. Node default 172×64.
- Place nodes on a rough grid: columns ~200 px apart, rows ~140–180 px apart.
- Left→right flow reads best: actors on the left, external systems right or bottom.
- Keep ≥24 px gaps; the validator warns on overlaps.
- Use `groups` for trust boundaries (VPC, cluster, on-prem) — label them.
- Prefer explicit edge `id`s and reference those in steps.

## Content guide

- Scenarios tell stories: a happy path plus at least one failure/edge case
  (declined payment, timeout, cache hit, retry) makes the diagram worth playing.
- A good step desc answers: **what happens, why, what comes next**. Mention real
  mechanics (idempotency keys, status transitions, thresholds) — that's the
  "steroids" part.
- Step titles: 2–6 words, verb-first ("Card declined", "Cache hit: 0.94").
- Reuse the same edges across scenarios; the walkthrough shows the same system
  behaving differently.

## Quality checklist (before delivering)

- [ ] `build.py` + `validate.py` run clean (0 errors)
- [ ] every step highlights something and has a non-trivial `desc`
- [ ] labels/subs within length limits; no overlapping nodes
- [ ] icons match component types (db for databases, agent/llm for AI, …)
- [ ] at least one failure or edge-case scenario when relevant
- [ ] spec saved at `diagrams/<slug>.spec.json`, html at `diagrams/<slug>.html`

## Examples

- `examples/order-flow.html` — classical microservices checkout, 3 scenarios
  (happy path, payment declined, out of stock)
- `examples/agentic-rag.html` — agentic RAG, 3 scenarios
  (simple Q&A, multi-hop research, semantic cache hit)

Their `.spec.json` files sit alongside and are the best reference for spec style.
