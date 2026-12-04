---
name: implementation-loop
description: Carry a change from task to pull request through an implementation loop - implement, run the project's checks, have a reviewer without this conversation's context review the diff, fix what it finds, and repeat until the review is clean (at most three rounds), then ask before opening the pull request. Use when implementing a feature or fix that ends in a pull request, or when the user asks for a review loop, a fresh-eyes review or an implementation loop before a PR.
license: MIT
metadata:
  summary: Implement, check, fresh-context review, fix, repeat; then ask before the PR.
  keywords: workflow,review,pull-request,quality,subagent
  repository: https://github.com/theandreas/agent-skills
  authors: theandreas
  grim.requires.agents.fresh-reviewer: "./fresh-reviewer:1"
---

# Implementation Loop

A change is done when a reviewer who has not seen how it was made finds
nothing important in it. You wrote the code and know what it is meant to
do, so you read the diff as you meant it. The loop hands the diff to a
reviewer that knows only the task.

## 1. Write the brief

Before any code, write down in a few lines:

- **Task**: what the user asked for, in their words where possible.
- **Acceptance criteria**: what has to be true when it is done.
- **Base**: the branch the pull request will target (usually the default
  branch).

The brief is the only thing the reviewer gets from you. Keep it free of
how you plan to solve the task.

## 2. Implement and check

- Work on a branch, never on the base itself.
- Read the project's agent instructions (`AGENTS.md`, `CLAUDE.md` or
  similar) and follow them.
- Run the checks the project defines: tests, linters, formatters, build.
  Find them in those instructions, the `Makefile`, `package.json`,
  `pyproject.toml` or the CI workflows. A failing check is fixed before
  any review. A check that cannot run here is noted for the summary.
- Commit, so that the review has a fixed state to read.

## 3. Review round

Hand the review to the `fresh-reviewer` agent, in a context of its own:
a subagent, or a new headless session of the agent CLI (for example
`claude -p`, `codex exec` or `opencode run`) when subagents are not
available. Each round gets a **new** reviewer, never one that has seen an
earlier round.

Give it exactly this, and nothing more:

```text
Task: <task from the brief>
Acceptance criteria: <criteria from the brief>
Base: <base branch>
Review the changes of the current branch against the base.
```

Do not pass your reasoning, the alternatives you dropped, the earlier
findings, or what you believe is fine. Anything you add steers the review
towards your own reading of the code.

## 4. Triage and fix

For each finding:

- **Confirmed** (you can name the input or state that breaks it): fix it,
  and add a test where one would have caught it.
- **Not a defect**: note in one line why, for the summary. A finding that
  comes back in a later round is a sign that the code reads wrong; make
  it clearer even if it is correct.

Run the checks again and commit.

## 5. Repeat or stop

- Stop when a round reports no **important** findings. Nits alone do not
  start another round; fix the cheap ones.
- Stop after the **third** round in any case, and report what is still
  open instead of going on.

## 6. Summary, then the pull request

Report to the user:

- what changed, and how the acceptance criteria are met;
- the checks run and their results, and any check that could not run;
- each review round: its findings, what was fixed, what was rejected and
  why, and anything still open.

**Ask before opening the pull request.** On approval, push the branch and
open the pull request against the base, with a description written for
its reviewers: what changed and why, how it was tested, and anything a
reviewer should look at first.
