"""Register the MCP server and the arena-modeling skill with the AI clients on this machine.

    arena-agent install [--client claude-code|claude-desktop|codex ...]
    arena-agent uninstall [--client ...]

Claude Code: `claude mcp add --scope user` (or ~/.claude.json), skill in ~/.claude/skills/arena-modeling.
Claude Desktop: %APPDATA%\\Claude\\claude_desktop_config.json (its chat has no skill folder; the server's
  arena_guide tool serves the same text).
Codex: [mcp_servers.arena-agent] in ~/.codex/config.toml, skill in ~/.agents/skills/arena-modeling
  (status also recognises the older ~/.codex/skills/arena-modeling location).
Cursor: mcpServers in ~/.cursor/mcp.json, skill in ~/.cursor/skills/arena-modeling.
Any other MCP client: register the command printed by `arena-agent install --print`.
"""
import json
import os
import re
import shutil
import stat
import subprocess
import sys

from . import paths

NAME = "arena-agent"
SKILL = "arena-modeling"
HOME = os.path.expanduser("~")
CLIENTS = ("claude-code", "claude-desktop", "codex", "cursor")


def server_command():
    """[exe, "mcp"]: the arena-agent executable next to this Python (uv tool / pip install), else on PATH, else
    python -m arena_agent."""
    here = os.path.join(os.path.dirname(sys.executable), "arena-agent.exe")
    if os.path.exists(here):
        return [here, "mcp"]
    found = shutil.which("arena-agent")
    if found:
        return [found, "mcp"]
    return [sys.executable, "-m", "arena_agent", "mcp"]


def codex_home():
    return os.environ.get("CODEX_HOME", os.path.join(HOME, ".codex"))


def desktop_config():
    return os.path.join(os.environ.get("APPDATA", HOME), "Claude", "claude_desktop_config.json")


def cursor_config():
    return os.path.join(HOME, ".cursor", "mcp.json")


def skill_target(client):
    return {"claude-code": os.path.join(HOME, ".claude", "skills", SKILL),
            "codex": os.path.join(HOME, ".agents", "skills", SKILL),
            "cursor": os.path.join(HOME, ".cursor", "skills", SKILL)}.get(client)


def detect():
    found = []
    if shutil.which("claude") or os.path.isdir(os.path.join(HOME, ".claude")):
        found.append("claude-code")
    if os.path.isdir(os.path.dirname(desktop_config())):
        found.append("claude-desktop")
    if shutil.which("codex") or os.path.isdir(codex_home()):
        found.append("codex")
    if shutil.which("cursor") or os.path.isdir(os.path.join(HOME, ".cursor")):
        found.append("cursor")
    return found


def _load_json(p):
    try:
        with open(p, encoding="utf-8") as f:  # closed before anything replaces it
            return json.load(f)
    except (OSError, ValueError):
        return {}


def _save_json(p, data):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    if os.path.exists(p):
        shutil.copy2(p, p + ".bak-arena-agent")
    tmp = p + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:  # close before replacing, or the copy can be empty
        json.dump(data, f, indent=2)
    os.replace(tmp, p)


def _copy_skill(client):
    dst = skill_target(client)
    src = paths.skill_dir()
    if not dst:
        return None
    if not os.path.isdir(src):
        return None  # no bundled skill (packaging without it): the arena_guide tool still serves the text
    if _linked_skill(dst):
        return dst
    if os.path.isdir(dst):
        shutil.rmtree(dst)
    elif os.path.exists(dst):  # a stray file where the skill folder belongs
        os.remove(dst)
    shutil.copytree(src, dst)
    return dst


def _linked_skill(path):
    if not path:
        return False
    try:
        attributes = os.lstat(path)
    except FileNotFoundError:
        return False
    # CC Switch 可以用 Windows junction 或符号链接同步，安装和卸载都交还给管理方。
    return stat.S_ISLNK(attributes.st_mode) or bool(
        getattr(attributes, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT)


TOML_BLOCK = re.compile(r"(?ms)^\[mcp_servers\.(?:\"arena-agent\"|arena-agent)(?:\.[^\]]*)?\]\n.*?(?=^\[(?!mcp_servers\.(?:\"arena-agent\"|arena-agent)[\].])|\Z)")


def _toml_str(s):
    return "'" + s + "'" if "'" not in s else json.dumps(s)


def _codex_mcp(cmd, remove=False):
    p = os.path.join(codex_home(), "config.toml")
    if os.path.exists(p):
        with open(p, encoding="utf-8") as f:
            txt = f.read()
    else:
        txt = ""
    new = TOML_BLOCK.sub("", txt).rstrip() + "\n"
    if not remove:
        args = ", ".join(_toml_str(a) for a in cmd[1:])
        new += (f"\n[mcp_servers.{NAME}]\ncommand = {_toml_str(cmd[0])}\nargs = [{args}]\n"
                "startup_timeout_sec = 120\ntool_timeout_sec = 3600\n")
    if new != txt:
        os.makedirs(os.path.dirname(p), exist_ok=True)
        if os.path.exists(p):
            shutil.copy2(p, p + ".bak-arena-agent")
        with open(p, "w", encoding="utf-8") as f:  # close before Codex reads it
            f.write(new.lstrip("\n"))
    return p


def _claude_code_mcp(cmd, remove=False):
    claude = shutil.which("claude")
    if claude:
        subprocess.run([claude, "mcp", "remove", "--scope", "user", NAME], capture_output=True, text=True)
        if remove:
            return "claude mcp remove"
        r = subprocess.run([claude, "mcp", "add", "--scope", "user", NAME, "--", *cmd], capture_output=True, text=True)
        if r.returncode == 0:
            return "claude mcp add --scope user"
    p = os.path.join(HOME, ".claude.json")  # no CLI (or it failed): edit the user config directly
    cfg = _load_json(p)
    cfg.setdefault("mcpServers", {}).pop(NAME, None)
    if not remove:
        cfg["mcpServers"][NAME] = {"type": "stdio", "command": cmd[0], "args": cmd[1:], "env": {}}
    _save_json(p, cfg)
    return p


def _desktop_mcp(cmd, remove=False):
    p = desktop_config()
    cfg = _load_json(p)
    cfg.setdefault("mcpServers", {}).pop(NAME, None)
    if not remove:
        cfg["mcpServers"][NAME] = {"command": cmd[0], "args": cmd[1:]}
    _save_json(p, cfg)
    return p


def _cursor_mcp(cmd, remove=False):
    p = cursor_config()
    cfg = _load_json(p)
    cfg.setdefault("mcpServers", {}).pop(NAME, None)
    if not remove:
        cfg["mcpServers"][NAME] = {"command": cmd[0], "args": cmd[1:]}
    _save_json(p, cfg)
    return p


MCP = {"claude-code": _claude_code_mcp, "claude-desktop": _desktop_mcp, "codex": _codex_mcp, "cursor": _cursor_mcp}


def install(clients=None):
    cmd = server_command()
    done = []
    for c in clients or detect():
        rec = {"client": c, "mcp": MCP[c](cmd)}
        rec["skill"] = _copy_skill(c)
        if _linked_skill(rec["skill"]):
            rec["skill_managed_externally"] = True
        if c == "claude-desktop":
            rec["note"] = "Restart Claude Desktop. Its chat has no skill folder; the arena_guide tool serves the guide."
        else:
            rec["note"] = f"Start a new {c} session to load the tools and the skill."
        done.append(rec)
    return {"command": cmd, "installed": done,
            "other_clients": {"mcpServers": {NAME: {"command": cmd[0], "args": cmd[1:]}}}}


def uninstall(clients=None):
    done = []
    for c in clients or detect():
        rec = {"client": c, "mcp": MCP[c](None, remove=True)}
        dst = skill_target(c)
        if _linked_skill(dst):
            rec["skill_managed_externally"] = True
        elif dst and os.path.isdir(dst):
            shutil.rmtree(dst)
            rec["skill_removed"] = dst
        done.append(rec)
    return {"uninstalled": done}


def status(client):
    if client == "codex":
        p = os.path.join(codex_home(), "config.toml")
        mcp = False
        if os.path.exists(p):
            with open(p, encoding="utf-8") as f:
                mcp = bool(TOML_BLOCK.search(f.read()))
    elif client == "claude-desktop":
        mcp = NAME in _load_json(desktop_config()).get("mcpServers", {})
    elif client == "cursor":
        mcp = NAME in _load_json(cursor_config()).get("mcpServers", {})
    else:
        mcp = NAME in _load_json(os.path.join(HOME, ".claude.json")).get("mcpServers", {})
    dst = skill_target(client)
    skill = os.path.exists(os.path.join(dst, "SKILL.md")) if dst else None
    if client == "codex" and not skill:
        legacy = os.path.join(codex_home(), "skills", SKILL, "SKILL.md")
        skill = os.path.exists(legacy)
    return {"mcp": mcp, "skill": skill}
