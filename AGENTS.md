<!-- harness-maker: content_hash=12786757fcfe15a1bd0fd74ca75641ff071efc04c1dd259ae06397a771bbbaf1 version=0.68.0 generated_at=2026-12-08T18:43:13.420033+00:00 -->
# AGENTS.md — harness-maker workflow guide

> **Production** preset · block strictness
> harness-maker  — skills are in `.agents/skills/`.

## Workflow overview

harness-maker provides 3 stages.
Invoke a stage by mentioning the skill name (e.g. `$hm-execute task-slug`).
Use this Codex spelling in next-step and recovery guidance; recommend only available skills.

### Stages

| Skill | Purpose |
|-------|---------|
| `$hm-spec` | Acceptance criteria, irreversible decisions; writes SPEC doc |
| `$hm-execute` | PLAN, tests RED, code GREEN, one review; no commits |
| `$hm-wrapup` | `hm check`, memory, single commit |

Each stage stops when it is done; the next one is the user's call, or the world model's under its Advance rule.

## Configuration

- `harness.yaml` — worktree isolation, reviewer list
- Worktree isolation: enabled
- Reviewers: standard verbosity

## Quality bar

All stage skills carry their own procedures. Each skill is self-contained —
you do not need to read AGENTS.md to execute a stage; invoke the stage skill
directly and follow the embedded procedure.

## Output Language

> **Output language.** Respond to the user in **ru**
> (ru→Russian, en→English, ko→Korean, ja→Japanese, others→English fallback) on **every turn** —
> the live chat output and the start/end summary banners, not only the onboarding
> interview. Code, identifiers, file paths, and the persisted deliverable documents
> (PLAN / RESEARCH / REVIEW / SPEC) stay in **Russian**.
<!-- @hm:output_language -->


## Project knowledge

To remember or fix a project fact the code does not show, use `$maker`, which reads `.agents/skills/project-knowledge/SKILL.md`: facts go to `.claude/memory/wiki.md`, not host auto-memory (personal preferences only).


## World model

**Maker** (`$maker`): fact, status, resume asks, unnamed or mid-stage; not build/fix. Live-task decisions → its PLAN/SPEC before replying. Mid-stage asides start `Maker —`, ≤ 6 lines; new work → `## Queued asks`; end ↩ stage·step.


<!-- @hm:user:project-rules -->
<!-- Project-specific rules (coding style, domain terms, agent invocation conventions). Preserved across harness-maker upgrades. -->
### Codex model routing

- The main agent uses GPT-6.2 Sol to propose implementation options, design the architecture, plan work, delegate tasks, and integrate results.
- Delegate coding, debugging, tests, builds, and authorized deployments to the `worker` role (GPT-6.1 Terra).
- Delegate documentation, summaries, and support work to `documentation` (GPT-6 Luna). Use `explorer` (Luna) for targeted read-only exploration.
- Give each subagent a clear scope and expected result, and select the designated role without a spawn-time model override.

<!-- @hm:/user:project-rules -->

<!-- @hm:user:extensions -->
<!-- Free-form AGENTS.md additions. Preserved across harness-maker upgrades. -->
<!-- @hm:/user:extensions -->
