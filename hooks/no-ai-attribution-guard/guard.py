"""Gatekeeper of the rule no-ai-attribution: deny text for git or its host that credits an AI agent.

Text credits an agent when a line starts with a Co-Authored-By, Assisted-by or Generated-by trailer
or a "Generated with" line that names one, or when a git identity (--author, user.name, user.email,
GIT_AUTHOR_* and GIT_COMMITTER_*) is one. A name counts when it is an agent's as a whole, as
"Claude Opus 5" or "copilot-swe-agent[bot]", or when its email is an agent's; "Claude Dupont" is not.

Reads grim's hook envelope on stdin. A shell command is split into its calls, and only the calls
that write are judged: git commit, tag, merge, notes, rebase, cherry-pick, revert and git config
of an identity; gh pr|issue|release create, edit, comment, review or merge; glab mr|issue|release
create, update, note, comment or merge; gh api and glab api with data and without GET. Their
arguments, the files they feed in (-F, --file, --body-file, --input, --notes-file, key=@file,
@file, < file, $(cat file)) and the command's here-documents are read. An MCP tool whose name
writes (create, update, merge, comment, ...) is judged by every string of its input. Any error
answers no opinion.
"""

import json
import os
import re
import shlex
import sys

BASE = (
    r"(?:Claude|Anthropic|Copilot|Codex|OpenAI|ChatGPT|GPT-?\d[\w.]*|Cursor|Gemini|Aider|Devin|"
    r"Junie|Qoder|Kiro|Windsurf|Cascade|Cline|OpenCode|Droid|Jules|Amp|Amazon\s+Q|Goose|Tabnine|"
    r"Cody|Grok|DeepSeek|Qwen)"
)
VENDOR = r"(?:(?:GitHub|Google|Amazon|Factory|Sourcegraph|Anthropic|OpenAI|xAI)\s+)?"
SUFFIX = (
    r"(?:[\s-]+(?:Code|CLI|Agent|Developer|Assistant|AI|Opus|Sonnet|Haiku|Fable|Pro|Flash|Max|"
    r"Mini|Turbo|Chat|SWE|Coder|Integration|\d[\w.]*|\([^)\n]*\)))*"
)
AGENT_NAME = re.compile(r"\s*" + VENDOR + BASE + SUFFIX + r"\s*", re.I)
AGENT_PREFIX = re.compile(r"\s*" + VENDOR + BASE + r"\b", re.I)
BOT_NAME = re.compile(r"\s*[\w.-]+\[bot\]\s*", re.I)
BASE_WORD = re.compile(r"(?<![a-z])" + BASE + r"(?![a-z])", re.I)
AGENT_MAIL = re.compile(
    r"noreply@anthropic\.com|(?:\d+\+)?copilot@(?:users\.noreply\.)?github\.com|cursoragent@cursor\.com"
    r"|noreply@aider\.chat|(?:noreply|codex)@openai\.com|[\w.-]*@ampcode\.com",
    re.I,
)
BOT_MAIL = re.compile(r"(?:\d+\+)?[\w-]+\[bot\]@users\.noreply\.github\.com", re.I)
TRAILER = re.compile(r"^[ \t>]*(?:Co-Authored|Assisted|Generated)-By:[ \t]*([^\n]*)", re.I | re.M)
GENERATED = re.compile(
    r"(?:^|\()[ \t>#*_-]*(?:[^\w\s]{1,2}[ \t]*)?Generated[ \t]+(?:with|by)[ \t:]*\[?([^\n\]()]{1,60})",
    re.I | re.M,
)
HEREDOC = re.compile(r"<<-?[ \t]*(['\"]?)(\w+)\1[^\n]*\n(.*?)\n[ \t]*\2[ \t]*$", re.S | re.M)
CAT_FILE = re.compile(r"\$\(\s*cat\s+(['\"]?)([^\s'\")]+)\1")
IDENTITY_ENV = re.compile(r"GIT_(?:AUTHOR|COMMITTER)_(?:NAME|EMAIL)=(.*)", re.S)
IDENTITY_KEY = re.compile(r"user\.(?:name|email)=(.*)", re.S)
FILE_FLAGS = ("-F", "--file", "--body-file", "--input", "--notes-file", "--field", "--raw-field")
GIT_WRITES = ("commit", "tag", "merge", "notes", "rebase", "cherry-pick", "revert")
GH_WRITES = ("create", "edit", "comment", "review", "merge", "close", "reopen")
GLAB_WRITES = ("create", "update", "note", "comment", "merge", "close", "reopen")
API_DATA = ("-f", "-F", "--field", "--raw-field", "--input")
MCP_WRITE = re.compile(
    r"create|update|edit|merge|add|post|reply|comment|submit|push|publish|write|review|release|note",
    re.I,
)


def is_agent(value):
    """True if a name, an email or "name <email>" is an agent's."""
    match = re.fullmatch(r"\s*([^<]*?)\s*(?:<([^>]*)>)?\s*", value)
    name, mail = (match.group(1), match.group(2) or "") if match else (value, "")
    if "@" in name and not mail:
        name, mail = "", name
    mail = mail.strip()
    if mail and (AGENT_MAIL.fullmatch(mail) or (BOT_MAIL.fullmatch(mail) and BASE_WORD.search(mail))):
        return True
    if AGENT_NAME.fullmatch(name):
        return True
    return bool(BOT_NAME.fullmatch(name) and BASE_WORD.search(name))


def credit_in_text(text):
    """The first trailer or "Generated with" line in the text that credits an agent, or None."""
    for match in TRAILER.finditer(text):
        if is_agent(match.group(1)):
            return "trailer", match.group(0).strip()
    for match in GENERATED.finditer(text):
        if AGENT_PREFIX.match(match.group(1)):
            return "line", match.group(0).strip()
    return None


def split_calls(command):
    """The command's calls as token lists, split at |, ;, &&, & and a new line; None if it does not tokenize."""
    lexer = shlex.shlex(command.replace("\\\n", " "), posix=True, punctuation_chars=";&|\n")
    lexer.whitespace = " \t\r"
    lexer.whitespace_split = True
    try:
        tokens = list(lexer)
    except ValueError:
        return None
    calls, current = [], []
    for token in tokens:
        if token and set(token) <= set("|&;\n"):
            calls.append(current)
            current = []
        else:
            current.append(token)
    calls.append(current)
    return [call for call in calls if call]


def strip_env(call):
    """The call without its leading VAR=value assignments."""
    index = 0
    while index < len(call) and re.match(r"[A-Za-z_]\w*=", call[index]):
        index += 1
    return call[index:]


def git_subcommand(args):
    """git's subcommand and its arguments, past the global options."""
    index = 1
    while index < len(args) and args[index].startswith("-"):
        index += 2 if args[index] in ("-c", "-C") else 1
    return (args[index], args[index + 1:]) if index < len(args) else ("", [])


def is_write(call):
    """True if the call writes a message, a body or an identity."""
    args = strip_env(call)
    if not args:
        return False
    program = os.path.basename(args[0])
    if program == "git":
        sub, rest = git_subcommand(args)
        return sub in GIT_WRITES or (sub == "config" and any(a in ("user.name", "user.email") for a in rest))
    if program not in ("gh", "glab") or len(args) < 2:
        return False
    if args[1] == "api":
        method = next((args[i + 1] for i, a in enumerate(args[:-1]) if a in ("-X", "--method")), "")
        method = method or next((a.split("=", 1)[1] for a in args if a.startswith("--method=")), "")
        return method.upper() != "GET" and any(a in API_DATA or a.startswith("--input=") for a in args)
    kinds = ("pr", "issue", "release") if program == "gh" else ("mr", "issue", "release")
    verbs = GH_WRITES if program == "gh" else GLAB_WRITES
    return len(args) > 2 and args[1] in kinds and args[2] in verbs


def identities(call):
    """The git identities the call sets."""
    found = []
    args = strip_env(call)
    for token in call[: len(call) - len(args)]:
        match = IDENTITY_ENV.match(token)
        if match:
            found.append(match.group(1))
    for index, token in enumerate(args):
        nxt = args[index + 1] if index + 1 < len(args) else ""
        if token.startswith("--author="):
            found.append(token.split("=", 1)[1])
        elif token == "--author" or token in ("user.name", "user.email"):
            found.append(nxt)
        else:
            match = IDENTITY_KEY.match(token)
            if match:
                found.append(match.group(1))
    return found


def file_paths(call):
    """The files the call feeds in as text."""
    paths = []
    for index, token in enumerate(call):
        nxt = call[index + 1] if index + 1 < len(call) else ""
        flag, eq, value = token.partition("=")
        if token in FILE_FLAGS or token == "<":
            value = nxt
        elif not (eq and flag in FILE_FLAGS):
            value = token if token.startswith("@") else ""
        if "=@" in value:
            value = value.split("=@", 1)[1]
        elif value.startswith("@"):
            value = value[1:]
        elif token in ("--field", "--raw-field") or flag in ("--field", "--raw-field"):
            value = ""
        if value and value != "-":
            paths.append(value)
        paths.extend(match.group(2) for match in CAT_FILE.finditer(token))
    return paths


def read_files(paths, cwd):
    chunks = []
    for path in paths:
        full = os.path.join(cwd, os.path.expanduser(path)) if isinstance(cwd, str) else path
        try:
            if os.path.isfile(full):
                with open(full, encoding="utf-8", errors="replace") as handle:
                    chunks.append(handle.read(1 << 20))
        except OSError:
            pass
    return chunks


def judge_command(command, cwd):
    """The credit a shell command writes, or None."""
    bodies = [match.group(3) for match in HEREDOC.finditer(command)]
    calls = split_calls(HEREDOC.sub("<<\\1\\2\\1", command))
    if calls is None:
        return credit_in_text(command) if re.search(r"\b(?:git|gh|glab)\b", command) else None
    writes = [call for call in calls if is_write(call)]
    if not writes:
        return None
    for call in writes:
        for value in identities(call):
            if is_agent(value):
                return "identity", value
        for text in call + read_files(file_paths(call), cwd):
            found = credit_in_text(text)
            if found:
                return found
    for text in bodies:
        found = credit_in_text(text)
        if found:
            return found
    return None


def strings(value, depth=0):
    """Every string in a JSON value."""
    if depth > 20:
        return
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for item in value.values():
            yield from strings(item, depth + 1)
    elif isinstance(value, list):
        for item in value:
            yield from strings(item, depth + 1)


def judge(envelope):
    tool = envelope.get("tool")
    if not isinstance(tool, dict):
        return None
    name = tool.get("name") if isinstance(tool.get("name"), str) else ""
    tool_input = tool.get("input") if isinstance(tool.get("input"), dict) else {}
    if name.startswith("mcp__"):
        if not MCP_WRITE.search(name.rsplit("__", 1)[-1]):
            return None
        for text in strings(tool_input):
            found = credit_in_text(text)
            if found:
                return found
        return None
    command = tool_input.get("command")
    return judge_command(command, envelope.get("cwd")) if isinstance(command, str) else None


REASONS = {
    "trailer": "remove the trailer",
    "line": "remove the line",
    "identity": "commit with the user's own git identity; if git has none, ask the user",
}


def main():
    answer = {}
    try:
        envelope = json.load(sys.stdin)
        found = judge(envelope) if isinstance(envelope, dict) else None
        if found:
            kind, text = found
            answer = {
                "decision": "deny",
                "reason": (
                    f"This credits an AI agent ({text[:80]!r}). Commits, pull requests, comments and "
                    f"issues name no agent as author or helper: {REASONS[kind]} and retry (rule "
                    "no-ai-attribution). If the user asked for it, the user writes it."
                ),
            }
    except Exception:  # noqa: BLE001 - a gatekeeper that crashes withholds every answer
        answer = {}
    json.dump(answer, sys.stdout)


if __name__ == "__main__":
    main()
