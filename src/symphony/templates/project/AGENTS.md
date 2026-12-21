# Symphony-managed project

This repository contains the user's product. Symphony is the separate
orchestrator that dispatches coding agents at `kanban/`, where each Markdown
ticket's `state:` frontmatter names its board column.

- Read `WORKFLOW.md` and the relevant tickets before changing the product.
- Run `symphony doctor ./WORKFLOW.md` before launching the orchestrator.
- `defaults: standard` loads packaged four-lane prompts and worktree hooks.
  Explicit workflow settings override those defaults.
- Use `symphony eject prompts`, `symphony eject hooks`, or `symphony eject all`
  to create project-local defaults for customization. Eject refuses overwrites.
- Worker prompts are rendered from the workflow's `prompts` configuration;
  workers do not consume the operator skill.
- Each ticket runs on its own `symphony/<ID>` Git worktree. Never hard-reset
  a worker worktree between turns; that discards in-progress work.
- If created with `--with-skill`, `skills/symphony-skill/SKILL.md` is the
  operator router. `.claude/skills/` links to that canonical skill directory.

## Codex task routing

When `codex.routing: sol-astra` is enabled, set `task_type` in each new
Markdown ticket. Use `docs` for writing (Sol low), `implementation` for
routine changes (Sol medium), `verification` for detailed checks (Sol high),
`investigation` for tracing behavior (Astra medium), or `complex-debugging`
for multi-component failures (Astra high). Missing or `auto` uses the workflow
model and effort. No classification is inferred from free text.

Optional ticket fields `model` and `reasoning_effort` override the selected
values independently. Both gpt-6.2-sol and gpt-6.3-astra accept low, medium,
high. Only Sol also accepts xhigh, max, ultra. Use `routing: disabled` under
`codex` to restore the standard workflow. Use the routing-enabled Symphony
checkout for both project creation and execution.
