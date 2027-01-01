"""Portable acceptance rules. Keep this file unchanged in project adapters."""
import hashlib
import json
import re
from pathlib import Path, PurePosixPath


def require(condition, message):
    if not condition:
        raise ValueError(message)


def text(value):
    return isinstance(value, str) and bool(value.strip())


def distinct(values, context):
    require(isinstance(values, list) and all(text(x) for x in values)
            and len(set(values)) == len(values), "Expected distinct strings for " + context)
    return set(values)


def validate_effects(key, scope, tests, decisions, review, observed):
    """Both adapters supply path -> observations for the actual reviewed delta."""
    paths = distinct(scope, key + " file scope")
    require(set(observed) == paths, "Review must cover the exact file scope: " + key)
    additional = distinct(review.get("additionalDecisions"), key + " additionalDecisions")
    require(additional <= set(decisions), "Review found an unlinked decision in " + key)
    require(text(review.get("noNewDecisions")) == (not additional),
            "Record additional decisions or explain why there are none: " + key)
    linked = set()
    for path, observations in observed.items():
        where = key + " · " + path
        require(isinstance(observations, list) and observations, "Missing change observations: " + where)
        for item in observations:
            require(isinstance(item, dict) and text(item.get("effect")) and text(item.get("check"))
                    and item["check"] in tests, "Document each effect and its declared test: " + where)
            refs = distinct(item.get("decisionRefs", []), where + " decisionRefs")
            require(bool(refs) != text(item.get("internalReason")) and refs <= set(decisions),
                    "Link behavior to approved decisions or explain a routine internal change: " + where)
            linked.update(refs)
    require(not paths or additional <= linked, "Missing observation for an additional decision: " + key)


def validate_report(path, snapshot, revision, key):
    body = Path(path).read_text(encoding="utf-8-sig")
    def mentions(value):
        return text(value) and re.search(r"(?<![\w-])" + re.escape(value) + r"(?![\w-])", body)
    require(mentions(snapshot) and mentions(revision),
            "Review evidence must identify the task snapshot and code revision: " + key)


def stage_inputs(rows, definitions, plan, files, evidence):
    """Fingerprint the reviewed work, excluding notes, generated views and the pending response."""
    receipts = [(row["batch"], row.get("receipt")) for row in rows if "batch" in row]
    payload = ["stage-inputs-v1", receipts, definitions, plan, files, evidence]
    body = json.dumps(payload, sort_keys=True, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
    return hashlib.sha256(body.encode("utf-8")).hexdigest()


def require_fresh(report, current, recovery):
    # Old reports can be replayed as history but cannot authorize a new closure.
    require(report.get("stageInputs") == current,
            "Stale stage review. " + recovery + " Review the current snapshot before closing.")


def validate_closure(topic, active, open_batches, open_choices, outcomes):
    """Resolve the current response first. The adapter verifies its tasks and implementation."""
    require(active is None or topic == active, "Stage closure requires the active milestone")
    require(not open_batches, "Review outstanding choices before closure")
    require(not open_choices, "Resolve or defer open choices before closure")
    require(all(item == "approved" for item in outcomes), "Resolve stage outcomes first")


MODULES = ("inventory.py", "review_policy.py", "preferences.py")


def source_digest(path):
    # Text mode permits a clean checkout with either LF or CRLF.
    return hashlib.sha256(path.read_text(encoding="utf-8").encode("utf-8")).hexdigest()


def shared_state(root, paths):
    """Read only explicitly named, project-relative copies of the shared code."""
    root = Path(root).resolve()
    require(isinstance(paths, dict) and set(paths) == set(MODULES), "Incomplete shared workflow paths")
    result = {}
    for key in MODULES:
        rel = paths[key]
        require(text(rel) and '\\' not in rel and ':' not in rel and
                all(x not in ('', '.', '..') for x in rel.split('/')) and rel.endswith('.py'),
                "Invalid shared workflow path for " + key)
        path = root
        for part in PurePosixPath(rel).parts:
            path = path / part
            require(not path.is_symlink() and root in path.resolve().parents, "Unsafe shared module " + key)
        require(path.is_file() and path.stat().st_size <= 2_000_000, "Missing or oversized module " + key)
        result[key] = source_digest(path)
    return result


def check_shared(root, manifest, paths):
    require(manifest.get("paths") == paths, "Shared workflow mapping changed")
    actual = shared_state(root, paths)
    require(manifest.get("sha256") == actual, "Shared workflow files differ from the adopted revision. "
            "Compare with upstream before accepting changes.")


def behavior(root, key, approved, *, feature=None, refs=None):
    """Check a design slice before planning and again for each consuming task.

    The adapters supply recorded authority. Never infer it from this document.
    Return the actual input for the task fingerprint, including unfinished drafts.
    """
    if key is None:
        return None, ["Missing behaviorRef. Review player behavior before planning."]
    require(text(key) and re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]*", key),
            "Invalid behaviorRef. Use a single behavior ID.")
    base = Path(root).resolve()
    path = base
    for part in ("docs", "planning", "behavior", key + ".json"):
        path = path / part
        require(not path.is_symlink() and base in path.resolve().parents,
                "Unsafe behavior path " + key)
    if not path.exists():
        return None, ["Missing behavior spec " + key]
    matches = [p.name for p in path.parent.iterdir() if p.name.casefold() == path.name.casefold()]
    require(matches == [path.name], "Ambiguous or incorrectly cased behavior ID " + key)
    require(path.is_file() and path.stat().st_size <= 2_000_000, "Invalid behavior file " + key)

    def unique(pairs):
        record = dict(pairs)
        require(len(record) == len(pairs), "Duplicate behavior field " + key)
        return record

    spec = json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=unique)
    require(isinstance(spec, dict) and spec.get("id") == key, "Behavior ID mismatch " + key)
    issues = []
    prefix = "Behavior " + key + ": "

    def check(ok, message):
        if not ok:
            issues.append(prefix + message)

    fields = {"id", "feature", "mode", "situation", "expected", "decisionRefs", "questions"}
    mode = spec.get("mode")
    check(mode in ("specified", "preserve", "playtest", "delegated"), "choose a valid mode")
    for field in ("feature", "situation", "expected"):
        check(text(spec.get(field)), "missing " + field)
    if feature is not None:
        check(spec.get("feature") == feature, "wrong feature")
    if "questions" in spec:
        distinct(spec["questions"], prefix + "questions")
        for question in spec["questions"]:
            check(False, "open question: " + question)
    else:
        check(False, "list questions explicitly")
    required = distinct(spec.get("decisionRefs", []), prefix + "decisionRefs")
    check(required, "link recorded decisions")
    if refs is not None:
        missing = required - distinct(refs, prefix + "task decisionRefs")
        check(not missing, "missing task links " + ", ".join(sorted(missing)))
    missing = required.difference(approved)
    check(not missing, "approval required for " + ", ".join(sorted(missing)))
    if mode == "preserve":
        fields.add("baseline")
        check(text(spec.get("baseline")), "identify the existing behavior and its evidence")
    if mode in ("playtest", "delegated"):
        name, keys = (("trial", {"variable", "setup", "observe", "decide", "authority"})
                      if mode == "playtest" else ("delegation", {"scope", "limits", "authority"}))
        fields.add(name)
        extra = spec.get(name, {})
        require(isinstance(extra, dict) and set(extra) <= keys, prefix + "invalid " + name)
        for k in sorted(keys):
            check(text(extra.get(k)), "missing " + name + "." + k)
        check(text(extra.get("authority")) and extra["authority"] in required,
              "link explicit " + name + " authority to a decision")
    require(set(spec) <= fields, prefix + "unexpected field(s) " + ", ".join(sorted(set(spec)-fields)))
    return spec, issues


def task_limits(spec, scopes, lookup, feature_field):
    """Task-only authority can cover only its original tasks on this behavior."""
    limits = {ref: set(scopes[ref]) for ref in (spec or {}).get("decisionRefs", [])
              if scopes.get(ref)}
    if not limits:
        return []
    for key in sorted(set.intersection(*limits.values())):
        task = lookup(key)
        if (task and task.get("id") == key and task.get("behaviorRef") == spec["id"]
                and task.get(feature_field) == spec.get("feature")
                and set(limits) <= set(task.get("decisionRefs", []))):
            return []
    return ["Outside task scope for this behavior: " + ", ".join(sorted(limits))]
