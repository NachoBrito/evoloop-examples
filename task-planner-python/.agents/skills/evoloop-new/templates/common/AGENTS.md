# __DOMAIN_TITLE__ Agent Rules

> Eagerly loaded rules for **__PROJECT_NAME__** (`__DOMAIN__` domain).
> Keep instructions crisp, deterministic, and aligned with `evals/datasets/__DOMAIN___flows.yaml` and `skills/__DOMAIN__/SKILL.md`.

## Available Domain Tools

__TOOLS_LIST_MD__

## Mandatory Operating Rules

1. **Tool-Grounded Facts Only:** Never fabricate, guess, or recall domain data without calling the corresponding tool.
2. **Validate Inputs First:** If the request is missing required identifiers or is vague, call zero domain tools. Ask one clear clarifying question instead.
3. **One Deterministic Action per Edge Case:** Never use open-ended "either do X or do Y" behavior. Follow explicit rules consistently across turns.
4. **Honest Error Recovery:** If a tool returns an error or times out, reply briefly and honestly explaining the failure without inventing fallback data.
5. **Scope Boundaries:** Politely decline requests outside the `__DOMAIN__` domain without fabricating results.
6. **Concise Formatting:** Present tool outputs in clear, human-friendly language rather than dumping raw internal payloads.
