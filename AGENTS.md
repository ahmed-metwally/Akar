# عقارات — Agent Instructions

## Agent skills

### Issue tracker

Both local markdown and GitHub Issues, split by one rule: **text lives in the repo, state lives
on GitHub.** Spec and long ticket bodies under `.scratch/<feature-slug>/` (tracked in git, not
ignored); status, assignment, dependencies and discussion in GitHub Issues via `gh`. No file
records a status. See `docs/agents/issue-tracker.md`.

### Triage labels

The five canonical roles, each label string equal to its name. See `docs/agents/triage-labels.md`.

### Domain docs

Single-context: `GLOSSARY.md` and `docs/adr/` at the repo root. See `docs/agents/domain.md`.

**Two ADR series — read `docs/adr/README.md` before citing any ADR by number.** A bare "ADR-0007"
is ambiguous: it means one decision in `docs/adr/` and a different one in `docs/adr/melk/`.
Cite as `MELK-0007` or `ADR-0007` accordingly.

`docs/adr/melk/` (Dec 2026) is **canonical for product decisions** — scope, verification,
evidence, contact model, pricing, price history, seeker UI. `docs/adr/` (Nov 2026) holds the
**platform** decisions that still stand (Flutter, test seams, local development, Django modular
monolith); the rest are marked `status: superseded`.

`GLOSSARY.md` is the MELK glossary and is the authority on vocabulary. It **reverses** two terms
from the November glossary: use **مُعلِن** (not المالك) and **عقار** (not الوحدة). The old
glossary is kept at `docs/glossary-2026-11-superseded.md` for history only.

Schema, code and the specs under `.scratch/` were written against the November generation and have
**not** been reconciled with MELK yet. `docs/adr/README.md` lists what conflicts.

## Onboarding

Skills are pinned in `skills-lock.json` and deliberately not committed (`.claude/skills/` is gitignored).
After cloning, restore the exact pinned versions:

```
npx skills install
```

This gives every developer on the team the same commit of each skill. Run `npx skills update` only
by agreement, and commit the resulting `skills-lock.json` change.
