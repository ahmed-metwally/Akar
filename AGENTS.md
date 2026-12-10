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

Single-context: `GLOSSARY.md` at the repo root and **`docs/adr/melk/` — the live decision set
(MELK-0001–0017)**. `docs/adr/` itself holds the **superseded** November series, kept for the
record only: every file there is marked `superseded` or carries a scoped supersession notice, and
nothing is built on it. Cite the live set as `MELK-NNNN` and the old one as `ADR-NNNN`. See
`docs/agents/domain.md`.

## Onboarding

Skills are pinned in `skills-lock.json` and deliberately not committed (`.claude/skills/` is gitignored).
After cloning, restore the exact pinned versions:

```
npx skills install
```

This gives every developer on the team the same commit of each skill. Run `npx skills update` only
by agreement, and commit the resulting `skills-lock.json` change.
