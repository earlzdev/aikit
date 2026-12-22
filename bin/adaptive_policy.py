"""Resolve a project-owned verification policy. Classifier data is never executable."""
import fnmatch
import hashlib
import json
import os
import re
import stat
import subprocess
from pathlib import Path

from aikit_state import digest, identifier, require

LEVELS = ("light", "standard", "strict")
TIERS = ("low", "middle", "top")
RISK = {"low": 0, "medium": 1, "high": 2, "critical": 2}
SIZE = {"tiny": 0, "small": 0, "medium": 1, "high": 2, "large": 2}
SENSITIVE = re.compile(
    r"auth(?:entication|orization|z|n)?|permission|access[_-]?control|\bacl\b|password|"
    r"privilege|is_admin|\badmin\b|\btoken\b|credential|secret|security|migrat|"
    r"public[_ -]?api|openapi|\bpolicy\b|routing|payment|deploy|\.github/|\.gitlab-ci", re.I)


def git(*args):
    return subprocess.check_output(["git", *args], timeout=60)


def inventory():
    """Track committed, dirty and untracked content across checkpoint and local modes."""
    files = {}
    paths = git("ls-files", "-z", "--cached", "--others", "--exclude-standard")
    for raw in sorted(set(paths.split(b"\0")) - {b""}):
        name = os.fsdecode(raw)
        p = Path(name)
        require(not any(parent.is_symlink() for parent in p.parents), "symlink parent: " + name)
        try:
            mode = p.lstat().st_mode
        except FileNotFoundError:
            continue
        if stat.S_ISLNK(mode):
            files[name] = "link:" + digest(os.readlink(p))
        elif stat.S_ISREG(mode):
            h = hashlib.sha256()
            with p.open("rb") as f:
                for block in iter(lambda: f.read(1024 * 1024), b""):
                    h.update(block)
            files[name] = f"{mode}:{h.hexdigest()}"
        else:
            raise ValueError(f"unsupported path or submodule: {name}")
    return files


def strings(value):
    require(isinstance(value, list) and all(isinstance(s, str) and s.strip() for s in value),
            "expected a list of nonempty strings")
    return value


def matches(path, patterns):
    return any(fnmatch.fnmatchcase(path, p) for p in patterns)


def load_yaml(path):
    """JSON directly, YAML through PyYAML or Ruby."""
    raw = path.read_text()
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        try:
            import yaml
        except ImportError:
            parser = "require 'yaml'; require 'json'; puts JSON.generate(YAML.safe_load(STDIN.read))"
            try:
                return json.loads(subprocess.check_output(["ruby", "-e", parser], input=raw,
                                                         text=True, timeout=10))
            except FileNotFoundError:
                raise ValueError("use PyYAML, Ruby, or an equivalent JSON policy via --config")
        else:
            try:
                return yaml.safe_load(raw)
            except yaml.YAMLError as exc:
                raise ValueError(str(exc)) from exc


def load_config(path):
    cfg = load_yaml(path)
    require(isinstance(cfg, dict) and cfg.get("adaptive", {}).get("enabled") is True,
            "adaptive.enabled must be true")
    checks = cfg["checks"]
    require(isinstance(checks, dict) and "full" in checks, "register a full check")
    for key, check in checks.items():
        identifier(key)
        require(isinstance(check, dict) and isinstance(check.get("command"), str)
                and check["command"].strip(), f"missing command for {key}")
        for field in ("paths", "capabilities", "needs"):
            strings(check.get(field, []))
        require(check.get("risk", "low") in RISK, f"invalid risk for {key}")
        require(type(check.get("timeout", 600)) is int and check.get("timeout", 600) > 0, "bad timeout")
        for field in ("always", "cache", "parallel"):
            require(type(check.get(field, False)) is bool, f"invalid {field} for {key}")
    order(checks, set(checks))
    for zone in cfg.get("zones", []):
        strings(zone["paths"])
        identifier(zone["key"])
    for cap, data in cfg["adaptive"].get("capabilities", {}).items():
        identifier(cap)
        strings(data["paths"])
        strings(data.get("depends_on", []))
        require(data.get("risk", "low") in RISK, "invalid capability risk")
        require(set(data.get("depends_on", [])) <= cfg["adaptive"]["capabilities"].keys(),
                "unknown dependency")
    require(set(strings(cfg["adaptive"].get("mandatory", []))) <= checks.keys(), "unknown mandatory check")
    return cfg


def order(checks, selected):
    result = []
    def visit(key, stack):
        require(key in checks, f"unknown check {key}")
        require(key not in stack, f"cyclic check dependency at {key}")
        if key not in result:
            for dep in checks[key].get("needs", []):
                visit(dep, stack | {key})
            result.append(key)
    for name in sorted(selected):
        visit(name, set())
    return result


def navigation(cfg):
    """Derived from config at every invocation, so no stale path index."""
    return dict(zones=[{k: z[k] for k in ("key", "paths", "rulebook") if k in z}
                       for z in cfg.get("zones", [])],
                capabilities=cfg["adaptive"].get("capabilities", {}),
                checks={k: {field: value for field, value in v.items()
                            if field in ("paths", "capabilities", "cost", "always", "risk", "needs")}
                        for k, v in cfg["checks"].items()},
                mandatory=cfg["adaptive"].get("mandatory", []))


def advice(data, cfg):
    require(isinstance(data, dict) and set(data) == {"complexity", "risk", "confidence",
            "reason", "paths", "checks"}, "invalid classifier fields")
    require(data["risk"] in RISK and data["complexity"] in SIZE, "invalid risk or complexity")
    require(type(data["confidence"]) in (int, float) and 0 <= data["confidence"] <= 1, "invalid confidence")
    require(isinstance(data["reason"], str) and 0 < len(data["reason"].strip()) <= 500, "invalid reason")
    require(set(strings(data["checks"])) <= cfg["checks"].keys(), "classifier requested unknown check")
    for path in strings(data["paths"]):
        require(not Path(path).is_absolute() and ".." not in Path(path).parts and
                not set("*?[]").intersection(path), "classifier must list exact relative paths")
    return data


def resolve(cfg, items, paths, *, previous=None, signals=(), cap=3):
    settings, checks = cfg["adaptive"], cfg["checks"]
    selected = set(settings.get("mandatory", []))
    selected.update(k for k, c in checks.items() if c.get("always"))
    reasons = list(signals)
    risk = max(RISK[i["risk"]] for i in items)
    complexity = max(SIZE[i["complexity"]] for i in items)
    if any(i["confidence"] < settings.get("min_confidence", .8) for i in items):
        reasons.append("low confidence")
    if not paths:
        reasons.append("unknown scope")
    if len(paths) > settings.get("max_light_files", 3):
        risk = max(1, risk)
    predicted = {p for item in items for p in item["paths"]}
    if previous:
        selected.update(previous["checks"])
        reasons.extend(previous["escalations"])
        risk = max(risk, LEVELS.index(previous["profile"]))
        complexity = max(complexity, TIERS.index(previous["builder"]))
        if set(paths) - predicted:
            reasons.append("scope expanded")
    zones = {z["key"] for z in cfg.get("zones", []) if any(matches(p, z["paths"]) for p in paths)}
    if len(zones) > 1:
        reasons.append("multiple zones")
    caps = settings.get("capabilities", {})
    affected = set()
    for path in paths:
        if SENSITIVE.search(path) or matches(path, settings.get("strict_paths", [])):
            reasons.append("sensitive path")
        if not path.lower().endswith((".md", ".rst", ".txt")):
            risk = max(risk, 1)
        owners = {k for k, data in caps.items() if matches(path, data["paths"])}
        affected.update(owners)
        direct = {k for k, c in checks.items() if k != "full" and matches(path, c.get("paths", []))}
        if not direct and not owners:
            reasons.append("unmapped path")
        selected.update(direct)
    while True:
        consumers = {k for k, data in caps.items() if affected.intersection(data.get("depends_on", []))}
        if consumers <= affected:
            break
        affected.update(consumers)
    for name in affected:
        targets = {k for k, c in checks.items() if name in c.get("capabilities", [])}
        if not targets:
            reasons.append("unmapped capability")
        selected.update(targets)
        risk = max(risk, RISK[caps[name].get("risk", "medium")])
    for item in items:
        selected.update(item["checks"])
    for key in order(checks, selected):
        risk = max(risk, RISK[checks[key].get("risk", "low")])
    if risk == 2 or reasons or "full" in selected:
        risk = 2
        selected.add("full")
    require(type(cap) is int and cap > 0, "positive review cap required")
    profile = LEVELS[risk]
    budget = settings.get("context", {})
    limits = {role: min(limit, budget.get(role, limit)) for role, limit in
              {"classifier": 4000, "implementer": [12000,40000,100000][max(risk,complexity)],
               "reviewer": [12000,30000,100000][risk], "acceptance": 20000}.items()}
    require(all(type(v) is int and v > 0 for v in limits.values()), "invalid context limit")
    return dict(profile=profile, builder=TIERS[max(risk,complexity)], reviewer=TIERS[risk],
                rounds=min(cap, risk+1), context=limits, paths=sorted(paths), zones=sorted(zones),
                capabilities=sorted(affected), checks=order(checks, selected),
                escalations=sorted(set(reasons)), reasons=[i["reason"] for i in items])
