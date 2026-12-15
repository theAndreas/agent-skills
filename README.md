# Agent skills

Skills, agents, rules and hooks for AI coding agents (Claude Code, Codex, OpenCode and others),
published with [Grimoire](https://grimoire.rs) to `ghcr.io/theandreas/agent-skills/<name>`.

| Package | Kind | What it does |
|---|---|---|
| [`implementation-loop`](skills/implementation-loop/SKILL.md) | skill | Implement, run the project's checks, have a reviewer without the conversation's context review the diff, fix, and repeat until clean (at most three rounds); then ask before opening the pull request. Installs `fresh-reviewer` with it. |
| [`fresh-reviewer`](agents/fresh-reviewer.md) | agent | A read-only reviewer that knows only the task, its acceptance criteria and the base branch. |
| [`no-ai-attribution`](rules/no-ai-attribution.md) | rule | Commits, pull requests and issues name no AI agent or model, nor the product running it, as author or helper: no co-author trailer, no "Generated with" line, no agent's git identity. |
| [`no-ai-attribution-guard`](hooks/no-ai-attribution-guard/hook.toml) | hook | Enforces `no-ai-attribution`: denies a commit, a git identity, a `gh` or `glab` write and a GitHub or GitLab MCP write that credits an AI agent. |

## Install

```sh
grim add --global ghcr.io/theandreas/agent-skills/implementation-loop:1
```

In a dev container with the `ai-tools` feature of
[theandreas/devcontainer-features](https://github.com/theandreas/devcontainer-features), this
is the default: the global Grimoire config lives in the shared volume and every new container
installs it.

The rule is added the same way; drop `--global` to declare it in a project's `grimoire.toml`:

```sh
grim add --global ghcr.io/theandreas/agent-skills/no-ai-attribution:1
```

A rule installs only into the clients that host rules: Claude Code, Copilot, Cursor, Kiro,
Antigravity and OpenCode, and Junie only from a project's `grimoire.toml`. Codex, Gemini and the
others skip it with a warning, so in the `ai-tools` dev container it reaches Claude Code and
OpenCode.

The hook enforces the rule, but it ships disarmed: grim arms a hook only with
`options.experimental.hooks` on in the scope it is declared in, and with the workspace's consent,
which `grim add` gives. Globally:

```sh
grim config set --global options.experimental.hooks true
grim add --global ghcr.io/theandreas/agent-skills/no-ai-attribution-guard:1
grim hook list --global                              # armed, or why not, per client
```

In a project, the option goes into its `grimoire.toml`, as grim reads it there alone for a
project's hooks; the global one does not count. The consent stays each clone's, which no file in
the repository can give: whoever clones it runs `grim consent allow`, or answers yes when
`grim install` asks in a terminal.

```sh
grim config set options.experimental.hooks true
grim add ghcr.io/theandreas/agent-skills/no-ai-attribution-guard:1
grim hook list
```

Globally it arms for Claude Code, Codex, Copilot and the other clients with a hook surface; from a
project's `grimoire.toml` for Claude Code and Qoder alone. It judges the shell tool where a client
names it `Bash`, as Claude Code does, and the MCP tools of GitHub and GitLab everywhere. It
catches a mistake and is no security boundary. Its handler needs `python3`.

## Develop

```sh
grim build skills/implementation-loop                 # validate
grim build agents/fresh-reviewer.md --kind agent      # --kind agent, or it packs as a rule
grim build rules/no-ai-attribution.md                 # a .md packs as a rule without --kind
grim build hooks/no-ai-attribution-guard              # a directory with hook.toml packs as a hook
python3 tests/no-ai-attribution-guard/run.py          # the hook's cases
grim install ./skills/implementation-loop             # try it in your clients, undeclared
```

A release is a new `version` in `publish.toml`, then the workflow Publish started by hand. A
version that is published already is skipped; a breaking change takes a new major version.
