#!/usr/bin/env python3
"""Merge portable Pi preferences without reading authentication or session files."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import re
import sys
import tempfile
import uuid


def merge_owned(current: dict, desired: dict) -> dict:
    merged = dict(current)
    for key, value in desired.items():
        if isinstance(value, dict) and isinstance(current.get(key), dict):
            merged[key] = merge_owned(current[key], value)
        else:
            merged[key] = value
    return merged


def owned_previous(current: dict, desired: dict) -> dict:
    previous = {}
    for key, value in desired.items():
        if key not in current:
            continue
        if isinstance(value, dict) and isinstance(current[key], dict):
            previous[key] = owned_previous(current[key], value)
        else:
            previous[key] = current[key]
    return previous


def read_object(path: Path) -> dict:
    value = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(value, dict):
        raise ValueError(f"Expected a JSON object: {path.name}")
    return value


def validate_portable(value: object) -> None:
    if isinstance(value, dict):
        for key, child in value.items():
            if key == "defaultProjectTrust" and child == "ask":
                continue
            if key == "maxSubagentSpawnsPerSession" and type(child) is int and child >= 0:
                continue
            normalized = re.sub(r"[^a-z]", "", key.lower())
            if any(word in normalized for word in (
                "secret", "password", "credential", "apikey", "accesstoken",
                "refreshtoken", "authorization", "authentication", "session", "trust",
            )) or normalized in {"auth", "token", "tokens", "oauth"}:
                raise ValueError("Portable Pi configuration contains a machine-local or sensitive key")
            validate_portable(child)
    elif isinstance(value, list):
        for child in value:
            validate_portable(child)


def guard_path(path: Path) -> None:
    for part in (path, *path.parents):
        # readlink also detects Windows junctions on Python 3.11.
        try:
            os.readlink(part)
            linked = True
        except OSError:
            linked = False
        if linked or part.is_symlink():
            raise ValueError(f"Refusing linked Pi configuration path: {path.name}")


def package_identity(source: object) -> str:
    name = source.get("source") if isinstance(source, dict) else source
    if not isinstance(name, str):
        raise ValueError("Pi package entries must be source strings or objects with a source")
    if name.startswith("npm:"):
        return "npm:" + name[4:].rsplit("@", 1)[0] if "@" in name[5:] else name
    return name


def merge_packages(current: object, desired: object) -> list:
    if not isinstance(current, list) or not isinstance(desired, list):
        raise ValueError("Pi packages must be arrays")
    owned = {package_identity(item): item for item in desired}
    result = []
    seen = set()
    for item in current:
        identity = package_identity(item)
        if identity in owned:
            if identity not in seen:
                replacement = owned[identity]
                if isinstance(item, dict):
                    fields = replacement if isinstance(replacement, dict) else {"source": replacement}
                    replacement = merge_owned(item, fields)
                result.append(replacement)
                seen.add(identity)
        else:
            result.append(item)
    result.extend(item for identity, item in owned.items() if identity not in seen)
    return result


def write_json(path: Path, value: dict) -> None:
    guard_path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(prefix=".pi-config-", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as stream:
            json.dump(value, stream, indent=2, ensure_ascii=False)
            stream.write("\n")
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("apply", "preview", "check"))
    parser.add_argument("--repo-root", type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument("--home-dir", "--home", dest="home", type=Path, default=Path.home())
    parser.add_argument("--platform", choices=("windows", "posix"), default="windows" if os.name == "nt" else "posix")
    args = parser.parse_args()
    source_root = args.repo_root / "config" / "pi"
    agent_root = args.home / ".pi" / "agent"
    mappings = [("settings.json", "settings.json"), ("web-search.json", "web-search.json"),
                ("subagents.json", "extensions/subagent/config.json")]
    if (source_root / "mcp.json").exists():
        mappings.append(("mcp.json", "mcp.json"))
    if (source_root / "lens.json").exists():
        mappings.append(("lens.json", ".pi-lens/config.json"))
    changes = []
    try:
        # Validate every input and target before making any changes.
        for source_name, destination_name in mappings:
            desired = read_object(source_root / source_name)
            validate_portable(desired)
            if source_name == "settings.json" and args.platform == "windows":
                overlay = read_object(source_root / "settings.windows.json")
                validate_portable(overlay)
                desired = merge_owned(desired, overlay)
            if source_name == "settings.json" and {"defaultProvider", "defaultModel", "enabledModels"} & desired.keys():
                raise ValueError("Pi provider, default model, and model availability must remain machine-local")
            if source_name == "lens.json" and args.platform == "windows" and (source_root / "lens.windows.json").exists():
                overlay = read_object(source_root / "lens.windows.json")
                validate_portable(overlay)
                desired = merge_owned(desired, overlay)
            if source_name == "mcp.json" and args.platform == "windows" and (source_root / "mcp.windows.json").exists():
                overlay = read_object(source_root / "mcp.windows.json")
                validate_portable(overlay)
                if set(overlay) - {"mcpServers"}:
                    raise ValueError("Pi MCP platform overlay may only contain mcpServers")
                servers = desired.get("mcpServers", {})
                additions = overlay.get("mcpServers", {})
                if not isinstance(servers, dict) or not isinstance(additions, dict):
                    raise ValueError("Pi mcpServers must be objects")
                for name, server in additions.items():
                    if not isinstance(server, dict) or not isinstance(servers.get(name, {}), dict):
                        raise ValueError("Pi MCP server configurations must be objects")
                    servers[name] = merge_owned(servers.get(name, {}), server)
                desired["mcpServers"] = servers
            destination = (args.home if source_name == "lens.json" else agent_root) / destination_name
            guard_path(destination)
            current = read_object(destination) if destination.exists() else {}
            merged = merge_owned(current, desired)
            if "packages" in desired:
                merged["packages"] = merge_packages(current.get("packages", []), desired["packages"])
            if source_name == "mcp.json" and "mcpServers" in desired:
                if not isinstance(current.get("mcpServers", {}), dict) or not isinstance(desired["mcpServers"], dict):
                    raise ValueError("Pi mcpServers must be objects")
                merged["mcpServers"] = merge_owned(current.get("mcpServers", {}), desired["mcpServers"])
            keys = [key for key in desired if key not in current or current[key] != merged[key]]
            if keys:
                previous = owned_previous(current, {key: desired[key] for key in keys})
                if "packages" in previous:
                    managed = {package_identity(item) for item in desired["packages"]}
                    previous["packages"] = [
                        item["source"] if isinstance(item, dict) else item
                        for item in current["packages"] if package_identity(item) in managed
                    ]
                # Never copy unknown machine-local keys into a snapshot.
                validate_portable(previous)
                changes.append((destination, destination_name, merged, keys, previous))
        for destination, name, merged, keys, previous in changes:
            print(f"{args.action}: {name}: {', '.join(keys)}")
            if args.action == "apply":
                snapshot = agent_root / "agent-kit-backups" / f"{uuid.uuid4().hex}.json"
                write_json(snapshot, {"file": name, "previous": previous,
                                      "previouslyAbsent": [key for key in keys if key not in previous]})
                write_json(destination, merged)
        if not changes:
            print("Pi configuration is up to date.")
        return 1 if args.action == "check" and changes else 0
    except (OSError, ValueError) as error:
        # JSON decoder messages can include input fragments; do not print values.
        message = "Invalid JSON in Pi configuration" if isinstance(error, json.JSONDecodeError) else str(error)
        print(f"Pi config sync failed: {message}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
