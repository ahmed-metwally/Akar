# Issue tracker: local markdown + GitHub Issues

This repo uses **both**. One rule keeps them from drifting:

> **Text lives in the repo. State lives on GitHub.**

- **Spec text** — `.scratch/<feature-slug>/spec.md`, canonical. It is long, it is in Arabic, it is
  reviewed alongside the code, and it is versioned in git.
- **State** — ticket status, triage label, assignee, dependencies and discussion live in GitHub
  Issues, canonical. Nothing in the repo records status.
- A GitHub issue **never duplicates spec text.** It carries a `Spec: .scratch/<slug>/spec.md` line
  and whatever discussion follows.
- **No `Status:` line in any file under `.scratch/`.** Status has exactly one home: the GitHub
  label. A file that also claims a status is the drift this rule exists to prevent.
- `.scratch/` is tracked in git. It is half the tracker, not scratch space.

## When a skill says "publish to the issue tracker"

Two steps, in order:

1. Write the text into `.scratch/<feature-slug>/` — `spec.md` for a spec, or
   `issues/<NN>-<slug>.md` for a ticket whose body is too long for an issue (schema, SQL, decision
   tables). Numbered from `01`.
2. Create the GitHub issue that points at it and carries the triage label:

```
gh issue create --title "<title>" --label ready-for-agent \
  --body "Spec: .scratch/<feature-slug>/spec.md"
```

A ticket short enough to live entirely in the issue body needs no file. Same rule either way: the
file holds text, GitHub holds state.

## When a skill says "fetch the relevant ticket"

Read the GitHub issue for state and discussion, then read the file it points at for the text.

## GitHub conventions

Infer the repo from `git remote -v`; `gh` does this automatically inside a clone. File issues only
into the user's own repo — never into `mattpocock/skills`, the repo these skills come from. In a
fork `gh` can default to the upstream parent, so before the first `gh issue create` of a session
check the target with `gh repo view --json nameWithOwner`.

- **Read an issue**: `gh issue view <number> --json number,title,body,labels,comments`
- **List issues**: `gh issue list --state open --json number,title,body,labels --jq '[.[] | {number, title, labels: [.labels[].name]}]'`, with `--label` / `--state` filters.
- **Sub-issue of a parent**: `gh issue create --parent <parent> ...`, or `gh issue edit <parent> --add-sub-issue <child>` (`gh` 2.94+). Older `gh`: `gh api --method POST repos/<owner>/<repo>/issues/<parent>/sub_issues -F sub_issue_id=<child-db-id>`. Without sub-issues, put `Part of #<parent>` at the top of the child body.
- **Blocking**: GitHub's native issue dependencies. `gh issue create --blocked-by <n>,<n> ...` or `gh issue edit <child> --add-blocked-by <blocker>` (`gh` 2.94+). Older `gh`: `gh api --method POST repos/<owner>/<repo>/issues/<child>/dependencies/blocked_by -F issue_id=<blocker-db-id>`, where the id is the numeric **database id** (`gh api repos/<owner>/<repo>/issues/<n> --jq .id`), not `#number` or `node_id`.
- **Count open blockers**: `gh api repos/<owner>/<repo>/issues/<n> --jq .issue_dependencies_summary.blocked_by` — `0` means startable.
- **Comment**: `gh issue comment <number> --body "..."`
- **Labels**: `gh issue edit <number> --add-label "..."` / `--remove-label "..."`
- **Close**: comment the explanation first, then `gh issue close <number>`. On an already-closed issue `gh issue close --comment` drops the comment and still exits 0.

Label strings are in `triage-labels.md`.

## Pull requests as a triage surface

**PRs as a request surface: no.** _(Set to `yes` if this repo treats external PRs as feature
requests; `/triage` reads this flag.)_

## Wayfinding operations

Used by `/wayfinder`. Same split: the map and its children are GitHub issues; long bodies are files.

- **Map**: an issue labelled `wayfinder:map` holding Notes / Decisions-so-far / Fog.
- **Child ticket**: an issue linked as a sub-issue of the map, labelled `wayfinder:<type>`
  (`research`/`prototype`/`grilling`/`task`), assigned to the driving dev once claimed.
- **Frontier**: the map's open children, minus any with an open blocker or an assignee; first in map
  order wins.
- **Claim**: `gh issue edit <n> --add-assignee @me`, the session's first write.
- **Resolve**: `gh issue comment <n> --body "<answer>"`, then `gh issue close <n>`, then append a
  pointer to the map's Decisions-so-far.
