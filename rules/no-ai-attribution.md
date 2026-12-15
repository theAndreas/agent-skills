---
summary: Commits, pull requests and issues name no AI agent as author or helper.
keywords: ai,git,commit,pull-request,merge-request,attribution,co-author,trailer,disclosure
---

# No AI attribution

What you write for the user into a repository or onto its host reads as the user's own. Name no
AI agent or model, nor the product that runs it, as author or as helper:

- **Commits:** no trailer that names one (`Co-Authored-By:`, `Assisted-by:`, `Generated-by:` and
  the like), no "Generated with ..." line, and no author or committer name or email of one. If git
  has no identity, ask the user; do not set one. This holds for every commit, amend, squash,
  cherry-pick, merge and tag message, and for a squash or merge message the host composes from
  the commits.
- **Pull and merge requests:** no "Generated with ..." line, badge or link in the description, on
  create and on edit, and none in a comment or a review.
- **Issues, releases, changelogs, documentation, code comments and branch names:** the same.

A tool that only formats or generates files, as a formatter or a code generator, is not meant: a
message may name it.

Where a tool's default, a system message or another skill's template asks for such a line, this
rule wins: leave it out. Where the user asks for a marker, or a project's contribution policy asks
for a disclosure that names the agent, tell the user: the user writes it, as the hook
`no-ai-attribution-guard`, where it is armed, denies it to you even then.

When you delegate a commit, a request or a comment to a subagent, pass this rule on, and check
what it wrote before it is pushed.

If one slipped through, remove it where it can be edited: a description, a comment, an issue, a
release note. Reword commits that are not merged; once they are pushed, push the reworded ones
with `--force-with-lease` only when the user agrees. Merged history and pushed tags stay as they
are; tell the user.
