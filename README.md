# Agent skills

Skills and agents for AI coding agents (Claude Code, Codex, OpenCode and others), published with
[Grimoire](https://grimoire.rs) to `ghcr.io/theandreas/agent-skills/<name>`.

| Package | Kind | What it does |
|---|---|---|
| [`implementation-loop`](skills/implementation-loop/SKILL.md) | skill | Implement, run the project's checks, have a reviewer without the conversation's context review the diff, fix, and repeat until clean (at most three rounds); then ask before opening the pull request. Installs `fresh-reviewer` with it. |
| [`fresh-reviewer`](agents/fresh-reviewer.md) | agent | A read-only reviewer that knows only the task, its acceptance criteria and the base branch. |

## Install

```sh
grim add --global ghcr.io/theandreas/agent-skills/implementation-loop:1
```

In a dev container with the `ai-tools` feature of
[theandreas/devcontainer-features](https://github.com/theandreas/devcontainer-features), this
is the default: the global Grimoire config lives in the shared volume and every new container
installs it.

## Develop

```sh
grim build skills/implementation-loop                 # validate
grim build agents/fresh-reviewer.md --kind agent      # --kind agent, or it packs as a rule
grim install ./skills/implementation-loop             # try it in your clients, undeclared
```

A release is a new `version` in `publish.toml`, then the workflow Publish started by hand. A
version that is published already is skipped; a breaking change takes a new major version.
