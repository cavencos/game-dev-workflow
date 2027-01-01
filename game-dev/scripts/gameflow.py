"""Optional small-project setup and local documentation builder. Python 3.9+."""
import argparse
import csv
from datetime import date
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import sys
import tempfile
from functools import lru_cache

ROLES = {
    "architect": "Follow Behavior before planning in workflow/design.md. Before task breakdown, check existing decisions. For new behavior give the lead a player-visible situation, options, a recommendation with consequences and one open question at a time. Save answers in the draft and prepare the behavior record. Reuse an approved baseline for covered fixes. Separate research, drafts and verified behavior. Publish only approved changes and maintain development cards.",
    "researcher": "Investigate the assigned question read-only. Return dated sources, observations, uncertainty and implications. The lead files the note.",
    "planner": "Follow Behavior before planning in workflow/design.md. Run behavior ID before splitting work. Verify the situation and expected result against recorded decisions. Return gaps to the lead. Limit trials and delegation to authorized bounds. Link each testable English brief via behaviorRef. Flag large tasks per lead classification. Check dependencies, affected rules, decision links, scenarios and evidence. Close only after independent acceptance with all four lists, no deviations or owner questions and the exact seal. Send verified work to the architect.",
    "developer": "Read task ID and its behavior record. Implement one ready task inside permitted files. Preserve the baseline on fixes. Respect trial and delegation limits. Run checks and report exact changes, observations, gaps and revision. Escalate new decisions before changing behavior. Never self-approve.",
    "tester": "Derive expectations from the approved situation, expected result and requirements before seeing the implementation. Write only authorized tests and evidence. Report reproduction steps and outcomes.",
    "reviewer": "Stay independent and read-only. Never review your own work. For summaries compare discussion excerpts and task scope with the frozen list. Return snapshot, source, finding and all omissions, additions and ambiguities. Missing sources are gaps. For implementation follow Implementation review in workflow/project.md. Derive changes and effects from baseline and submission, including settings, scenes, tests and new files. Audit behavior and docs both ways. Use submission TASK_ID before acceptance. Bind each effect to a declared test and decision IDs or internal rationale. Explain empty additionalDecisions in noNewDecisions. Return implemented, additionalDecisions, deviations and ownerQuestions even if empty, coverage limits and verdict. Flag unauthorized behavior even with passing tests. Require independent tests on high-risk work.",
}
ROLE_DESCRIPTIONS = {
    "architect": "Design rules and maintain approved cards.",
    "researcher": "Investigate sources read-only.",
    "planner": "Plan scoped tasks and verify closure.",
    "developer": "Implement and test one ready task.",
    "tester": "Test independently against requirements.",
    "reviewer": "Review decisions or implementation independently, read-only.",
}
GUIDE = """# Game development workspace

Use this game's files, the owner's language, stable IDs and English briefs. Import no assumptions. Preserve unrelated work.

## Resume

At the root run `python3 -B tools/gameflow.py status --brief` once per new chat or «Продолжим». It verifies and shows PROJECT_STATE.md with next steps. Read workflow/PENDING.md if present. Resolve warnings before dependent work. Answer status requests read-only. Without Python read both files directly. On Windows try `py -3`.

Use `find QUERY --index` then `show KEY`, `impact KEY` or `task ID`. After changes run `build --brief` then `check --brief`. Omit --brief for full batches or task snapshots. Generated views grant no authority. Read only relevant guide sections.

## Coordinate

The lead delegates substantive work to game_architect, game_researcher, game_planner, game_developer, game_tester or game_reviewer when available. Send role, revision, task, source references, scope, permitted writes, acceptance criteria and required evidence. One writer per file. Wait for dependencies. Specialists return brief findings, changes, test totals, full failure diagnostics, blockers and evidence links. Never subdelegate, edit the journal or approve for the owner. If solo, follow the role locally and leave required independent checks pending. Keep one chat. Never require extra prompts or package a release unless asked.

Only the lead records checkpoints with `record --batch ID` for a response or `record --no-decisions` for progress. Recheck revision. Save result, checks, references, open question and next action. Without Python date workflow/PENDING.md and reconcile before recording. Only the lead handles private preferences per workflow/project.md. Consult relevant confirmed preferences, remember explicit requests promptly and review other candidates together after the task. Preferences grant no authority.

## Decisions and evidence

- Follow Behavior before planning in workflow/design.md. Before task breakdown the lead and architect check existing decisions. For new behavior show a player-visible case, options and a recommendation with consequences. Ask one question at a time. Save each answer in the draft. Honor explicit and partial answers. Skip discussion for covered fixes. After capture require `behavior ID` to pass before splitting work. Link briefs via behaviorRef. Leave choices open only within approved limits for trials or delegation.
- Pause dependent work for new experience, architecture, acceptance or scope decisions. Preserve behavior and continue independent routine work. Silence, demos and reviews never authorize choices.
- Recover unfinished batches first. Follow Decision summaries and Summary review in workflow/project.md. The lead classifies scope by affected systems, commitments, reversal cost and architecture. Honor owner classification. If uncertain use large. Before approval run `present TOPIC BATCH --scope ordinary|large|stage-close`. Require independent game_reviewer completeness checks before showing large or stage-end summaries. Use --review for one requested check and review-mode all only by explicit request. At each boundary give one short ordered list of settled, proposed and deferred choices with consequences. Ask only for outstanding choices. Save answers immediately with `resolve` and link approved items to architecture or development cards. Publish only approved scope.
- Follow Development, Implementation review and Implementation integrity in workflow/project.md. Audit code and documentation both ways for every submission, affected systems at stage end, initial adoption and full audits on request. Distinguish observed behavior, decisions and drafts. Include all four lists in one short task summary. Route clear defects directly to the developer and repeat independent review. Have the architect update verified records. Task completion cannot accept a milestone.
- Stop on unexpected implementation or evidence changes. Use `changes`, identify the task and request independent review. Capture the exact `submission TASK_ID` before acceptance. Require affirmative independent review and the exact seal from `changes TASK_ID` before marking done. Preserve old evidence. Never regenerate a baseline or seal to clear a mismatch. Require a clean check before acceptance or publication.

## Workflow updates

Preserve workflow/upstream.json. Compare upstream only on explicit request with `compare.py GAME --shared` from the requested distribution. Check local adapters and tests separately. Never silently refresh a mismatch. For «Обнови воркфлоу» or "Update the workflow" follow [the update procedure](workflow/UPDATES.md). Apply compatible changes to this project and the active game-dev installation. Verify both even if the game matches. «Проверь обновления» is read-only. Never update on ordinary continuation.
"""
STAMP = "<!-- game-dev generated -->"
MARK = "game-dev/v5"
KEY = re.compile(r"[A-Za-z][A-Za-z0-9_-]*")
def require(value, message):
    if not value:
        raise ValueError(message)

def valid(s):
    return isinstance(s,str) and bool(s.strip())

def identifier(key):
    require(isinstance(key,str) and KEY.fullmatch(key),f"Invalid ID {key}")
    return key

def dump(data):
    return json.dumps(data,ensure_ascii=False,allow_nan=False,indent=2,sort_keys=True)+"\n"

def journal_text(data):
    return dump({k:v for k,v in data.items() if k!="_legacy"})

def parse_json(p,body):
    def pairs(xs):
        require(len(xs)==len(dict(xs)),f"Duplicate JSON key in {p.name}")
        return dict(xs)
    return json.loads(body,object_pairs_hook=pairs)

def read(p):
    return parse_json(p,p.read_text(encoding="utf-8-sig"))

def inside(root,rel):
    path=root/rel
    require(not Path(rel).is_absolute() and ".." not in Path(rel).parts
            and root in path.resolve().parents and not path.is_symlink(),f"Unsafe path {rel}")
    return path

def persist(p,body):
    p.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=p.parent,delete=False) as t:
        t.write(body.encode("utf-8"))
    try:
        os.replace(t.name,p)
    finally:
        Path(t.name).unlink(missing_ok=True)

@lru_cache(maxsize=2)
def sibling(name):
    # Load the sibling installed by this generator, even when imported as a library.
    spec=importlib.util.spec_from_file_location("game_"+name,Path(__file__).with_name(name+".py"))
    module=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

def inventory():
    return sibling("inventory")


policy = sibling("review_policy")
SHARED = {name: "tools/"+name for name in policy.MODULES}
UPSTREAM = "workflow/upstream.json"


def manifest(shared, legacy=None):
    info = {"name":"Game Dev Workflow", "url":"https://github.com/cavencos/game-dev-workflow",
            "version":"1.3.0", "checkPolicy":"explicit-owner-request-only",
            "channel":"stable", "checkRequest":"Проверь обновления", "updateRequest":"Обнови воркфлоу",
            "updateTargets":["project","game-dev"], "migrationPolicy":"explicit-compatible-update",
            "shared":{"paths":SHARED, "sha256":shared}}
    if legacy is not None:
        info["legacy"]=legacy
    return info


def integrity_hash(value):
    return hashlib.sha256(dump(value).encode("utf-8")).hexdigest()

BASELINE="workflow/implementation.json"

def init(root,title):
    require(valid(title) and len(title.splitlines())==1,"Give a one-line game title")
    home=Path(__file__).resolve().parents[1]
    require((home/"SKILL.md").is_file(),"Initialize from the installed skill")
    outputs={"AGENTS.md":GUIDE, ".codex/config.toml":
             "[agents]\nenabled = true\nmax_concurrent_threads_per_session = 3\n",
             "tools/gameflow.py":Path(__file__).read_text(encoding="utf-8"),
             "tools/inventory.py":(home/"scripts/inventory.py").read_text(encoding="utf-8"),
             "tools/review_policy.py":(home/"scripts/review_policy.py").read_text(encoding="utf-8"),
             "tools/preferences.py":(home/"scripts/preferences.py").read_text(encoding="utf-8"),
             "tools/reader.html":(home/"assets/reader.html").read_text(encoding="utf-8")}
    outputs[UPSTREAM]=dump(manifest({k:policy.source_digest(home/"scripts"/k) for k in SHARED}))
    outputs["workflow/UPDATES.md"]=(home/"references/updates.md").read_text(encoding="utf-8")
    for name in ("project","design"):
        outputs["workflow/"+name+".md"]=(home/"references"/(name+".md")).read_text(encoding="utf-8")
    for role,rule in ROLES.items():
        name="game_"+role
        instructions=(rule+" Use only assigned inputs and relevant guide sections. Respect write limits. "
                      "No subagents, journal edits, private preferences or owner approvals. "
                      "Escalate new material choices with options and impact. Preserve behavior and continue independent work. "
                      "Return concise evidence, test totals, full failure diagnostics and blockers.")
        outputs[".codex/agents/"+name+".toml"]=(
            f'name = "{name}"\ndescription = {json.dumps(ROLE_DESCRIPTIONS[role])}\n'
            f'developer_instructions = {json.dumps(instructions)}\n')
    journal={"format":MARK,"game":title,"history":[{
        "date":str(date.today()),"stage":"concept","role":"architect","summary":"Workspace initialized.",
        "next":"Use the owner's brief to identify the core player action and the smallest playable test. Ask only for a missing decision.",
        "refs":[]}]}
    for folder in ("architecture","development","decisions","topics","research","planning/milestones","planning/behavior","planning/tasks"):
        outputs["docs/"+folder+"/.gitkeep"]=""
    root.mkdir(parents=True,exist_ok=True)
    # Never merge into another workflow. Existing engine files may coexist.
    for rel in ("AGENTS.md","AGENTS.override.md","PROJECT_STATE.md","Start.html","workflow","docs",
                ".codex","tools/workflow.py","tools/gameflow.py","tools/inventory.py","tools/review_policy.py","tools/preferences.py","tools/reader.html"):
        p=inside(root,rel)
        require(not p.exists(),f"Existing {rel}. Use this project's own workflow.")
    scanner=inventory()
    attributes=inside(root,".gitattributes")
    if not attributes.exists():
        # Match the inventory's byte-exact default. Git must never convert
        # unfamiliar inputs, even when their bytes look like ordinary text.
        patterns={"*"+suffix for suffix in scanner._TEXT}
        patterns.update(name for name in scanner._TEXT_NAMES if "." not in name)
        patterns.update(name.capitalize() for name in scanner._TEXT_NAMES if "." not in name)
        outputs[".gitattributes"]=(
            "# Keep binary and unfamiliar inputs byte-exact across checkouts.\n"
            "* -text\n.gitattributes text eol=lf\n"
            +"".join(f"{pattern} text=auto eol=lf\n" for pattern in sorted(patterns)))
    baseline={"origin":"init","files":scanner.scan(root),"historical":{},"behaviorRequired":True}
    journal["implementationBase"]=integrity_hash(baseline)
    outputs[BASELINE]=dump(baseline)
    outputs["workflow/progress.json"]=dump(journal)
    made=[]
    try:
        for folder in (".codex/agents","docs/architecture","docs/development","docs/decisions","docs/research","docs/topics",
                       "docs/planning/milestones","docs/planning/behavior","docs/planning/tasks","docs/generated","tools","workflow"):
            p=inside(root,folder)
            if not p.exists():
                for sub in reversed([p,*p.parents]):
                    if not sub.exists():
                        sub.mkdir()
                        made.append(sub)
        for rel,body in outputs.items():
            p=inside(root,rel)
            with p.open("x",encoding="utf-8",newline="\n") as f:
                made.append(p)
                f.write(body)
        for rel,body in render(root,read(root/"workflow/progress.json")).items():
            p=inside(root,rel)
            with p.open("x",encoding="utf-8",newline="\n") as f:
                made.append(p)
                f.write(body)
    except BaseException:
        for p in reversed(made):
            try:
                if p.is_file():p.unlink()
                else:p.rmdir()
            except OSError:
                pass
        raise
    print("Initialized",root)

def catalog(root,section):
    result={}
    folder=inside(root,"docs/"+section)
    require(folder.is_dir(),"Missing docs/"+section)
    for p in sorted(folder.glob("*.json"),key=lambda path:path.name):
        item=read(inside(root,p.relative_to(root)))
        key=identifier(item["id"])
        require(p.stem==key and key.lower() not in {k.lower() for k in result},f"Duplicate or mismatched ID {p.name}")
        result[key]=item
    return result

def translated(d):
    return isinstance(d,dict) and valid(d.get("ru")) and valid(d.get("en"))

def compile_cards(root,decisions):
    cards=catalog(root,"architecture")
    writers={}
    mutable=set()
    edges=[]
    for key,c in cards.items():
        require(valid(c["kind"]) and translated(c["name"]) and translated(c["description"]),f"Missing text in {key}")
        d=decisions.get(c["decision"],{})
        require(d.get("status")=="approved",f"Missing current decision approval for {key}")
        for field,f in c.get("fields",{}).items():
            path=key+"."+identifier(field)
            require(translated(f["name"]) and translated(f["description"]),f"Missing languages for {path}")
            require(f["mode"] in ("state","config","derived") and f["status"] in ("agreed","prototype","open")
                    and valid(f["type"]) and valid(f["domain"]) and "unit" in f and "value" in f,path)
            if f["status"]=="open":require(f["value"] is None,"Unknown value must be null "+path)
            if f["mode"]=="state":mutable.add(path)
        for sample in c.get("examples",[]):
            require("given" in sample and "expect" in sample,"Incomplete example for "+key)
        for link in c.get("links",[]):
            dest=link["target"]
            typ=identifier(link["type"])
            fields=link.get("fields",[])
            require(dest in cards and isinstance(fields,list) and len(set(fields))==len(fields),
                    f"Invalid link from {key} to {dest}")
            if typ in ("READS","WRITES"):require(fields,"Missing fields on "+typ)
            if typ=="WRITES":require(c["kind"]=="system","Only a system may write "+dest)
            for field in fields:
                addr=dest+"."+field
                require(field in cards[dest].get("fields",{}),"Missing "+addr)
                if typ=="WRITES":
                    require(addr not in writers,"Multiple writers for "+addr)
                    writers[addr]=key
            edge={"source":key,"target":dest,"type":typ,"fields":sorted(fields)}
            require(edge not in edges,"Duplicate link in "+key)
            edges.append(edge)
    require(mutable==set(writers),"Check WRITES for "+", ".join(sorted(mutable.symmetric_difference(writers))))
    edges.sort(key=dump)
    return cards,edges,writers

def digest(obj):
    return hashlib.sha256(dump(obj).encode("utf-8")).hexdigest()[:20]

def strings(values,label,empty=True):
    require(isinstance(values,list) and (empty or values) and all(valid(v) for v in values),
            f"Expected nonblank strings in {label}")
    require(len(set(values))==len(values),f"Duplicate entry in {label}")
    return values

def project_path(root,rel,existing=True):
    from pathlib import PureWindowsPath
    require(valid(rel) and not PureWindowsPath(rel).drive and "\\" not in rel
            and not any(x in (".","..","") for x in rel.split("/"))
            and not any(ord(ch)<32 for ch in rel) and ":" not in rel,
            f"Use a relative project path with forward slashes: {rel}")
    path=inside(root,rel)
    if existing:
        require(path.is_file(),f"Missing file {rel}")
    return path

def decision_index(root,data=None):
    """Derive validity per decision so editing one item cannot invalidate its neighbors."""
    result={}
    for key,d in catalog(root,"decisions").items():
        identifier(d["topic"])
        status=d.get("status","proposed")
        require(status in ("proposed","settled","deferred","rejected","approved"),"Invalid status "+key)
        require(all(valid(d.get(k)) for k in ("outcome","scope","impact")),"Missing outcome, scope or impact "+key)
        strings(d.get("alternatives",[]),key+" alternatives")
        if "behaviorRef" in d:identifier(d["behaviorRef"])
        for task in strings(d.get("taskIds",[]),key+" taskIds"):
            identifier(task)
        revision=digest({k:v for k,v in d.items() if k not in ("approval","reviewed","status")})
        if status=="approved" and (not valid(d.get("approval")) or d.get("reviewed")!=revision):
            status="needs_confirmation"
        require("supersededBy" not in d,"supersededBy is derived: "+key)
        result[key]={**d,"status":status,"revision":revision}
    # A proposal, even with an answer awaiting capture, cannot retire an active rule.
    if data is None:data=read(inside(root,"workflow/progress.json"))
    order={}
    for n,event in enumerate(data["history"]):
        if "batch" in event:
            batch=data["reviews"][event["batch"]]
            for key in batch.get("answer",{}).get("approved",[]):
                require(key not in order,"Duplicate decision in journal: "+key)
                order[key]=n
    for key,d in result.items():
        if "supersedes" not in d:continue
        parent=identifier(d["supersedes"])
        require(parent in result and parent in order and parent!=key,
                "Expected a recorded predecessor for "+key)
        require(valid(d.get("rationale")),"Explain why the decision changed: "+key)
        if key not in order:continue
        require(order[parent]<order[key],"Replacement must follow its predecessor: "+key)
        previous=result[parent]
        require("supersededBy" not in previous,"Competing replacements for "+parent)
        previous["supersededBy"]=key
    for row in result.values():
        if "supersededBy" in row and row["status"]=="approved":row["status"]="superseded"
    return result

def decision_history(root,data,key):
    decisions=decision_index(root,data)
    require(key in decisions,"Unknown decision "+key)
    while "supersedes" in decisions[key]:
        key=decisions[key]["supersedes"]
    chain=[]
    while key:
        row=decisions[key]
        chain.append({k:row[k] for k in ("id","outcome","scope","rationale","status","supersedes",
                                          "supersededBy","approval","revision") if k in row})
        key=row.get("supersededBy")
    print(dump({"history":chain}))

def review_required(batch):
    require(batch["scope"] in ("ordinary","large","stage-close") and
            batch["mode"] in ("selective","all") and type(batch["requested"]) is bool,
            "Invalid summary review settings")
    return batch["scope"]!="ordinary" or batch["mode"]=="all" or batch["requested"]

def stage_inputs(root,data):
    tasks=catalog(root,"planning/tasks")
    plan=[catalog(root,"planning/milestones"),tasks]
    evidence={}
    for key,task in tasks.items():
        if task.get("evidence"):
            path=project_path(root,task["evidence"],existing=False)
            evidence[key]=inventory().fingerprint(path) if path.is_file() else None
    # Include drafts before task IDs exist. Keep v5 stage hashes when empty.
    folder=inside(root,"docs/planning/behavior")
    if folder.exists():
        behavior={p.stem:policy.behavior(root,p.stem,())[0] for p in folder.iterdir()
                  if p.suffix==".json" and KEY.fullmatch(p.stem)}
        if behavior:plan.append(behavior)
    return policy.stage_inputs(data["history"],definitions(root),plan,inventory().scan(root),evidence)

def snapshot(name,batch,inputs=None):
    parts=[name]+[batch[k] for k in ("topic","items","scope","mode","requested","author")]
    return digest(parts if inputs is None else parts+[inputs])

def current_snapshot(root,data,name,batch):
    return snapshot(name,batch,stage_inputs(root,data) if batch["scope"]=="stage-close" else None)

def verify_summary(name,batch):
    if not review_required(batch):return
    reports=batch.get("reports",[])
    require(reports,"Independent summary review required: "+name)
    report=reports[-1]
    require(report["snapshot"]==snapshot(name,batch,report.get("stageInputs")),"Review snapshot mismatch: "+name)
    require(valid(report["source"]) and valid(report["note"]) and valid(report["reviewer"]) and
            batch["author"].strip().casefold()!=report["reviewer"].strip().casefold(),
            "Independent reviewer and discussion source required: "+name)
    require(all(r["gaps"]==[] for r in reports),"Resolve summary gaps before approval: "+name)

def open_choices(root,topic,current=None):
    if current is None:current=decision_index(root)
    choices=[d for d in current.values()
             if d["topic"]==topic and d["status"] in ("proposed","settled")]
    return choices,[{"id":d["id"],"revision":d["revision"]} for d in choices]

def large_scope(root,items):
    ids={item["id"] for item in items}
    scoped={task for key,d in catalog(root,"decisions").items() if key in ids for task in d.get("taskIds",[])}
    return any(t.get("size")=="large" and (t["id"] in scoped or ids.intersection(t.get("decisionRefs",[])))
               for t in catalog(root,"planning/tasks").values())


def present(root,data,args):
    """Prepare a draft. The lead shows it to the owner only after required review."""
    topic=identifier(args.topic)
    name=identifier(args.batch)
    reviews=data.setdefault("reviews",{})
    require(name not in reviews,"Use a new batch ID")
    choices,items=open_choices(root,topic)
    scope=args.scope
    if scope=="ordinary" and large_scope(root,items):
        scope="large"
    require(choices or (args.empty and scope!="ordinary"),"No open choices for "+topic)
    require(not (args.empty and choices),"Open choices exist: "+topic)
    require(valid(args.author),"Identify the summary author")
    batch={"topic":topic,"items":items,"scope":scope,"author":args.author,
           "mode":data.get("reviewMode","selective"),"requested":args.review}
    opened=[k for k,r in reviews.items() if r["topic"]==topic and "answer" not in r
            and "replacedBy" not in r and not any(h.get("batch")==k for h in data["history"])]
    if opened or args.replaces:
        require(opened==[args.replaces],"Resume or explicitly replace the open batch: "+str(opened))
        prior=reviews[args.replaces]
        if review_required(prior):batch["requested"]=True
        prior["replacedBy"]=name
    stamp=current_snapshot(root,data,name,batch)
    reviews[name]=batch
    persist(inside(root,"workflow/progress.json"),journal_text(data))
    print(dump({"batch":name,"items":choices,"snapshot":stamp,
                "scope":scope,"reviewRequired":review_required(batch)}))

def review_summary(root,data,args):
    """The lead transcribes the independent reviewer's actual report."""
    name=identifier(args.batch)
    batch=data["reviews"][name]
    require("answer" not in batch and "replacedBy" not in batch and
            not any(h.get("batch")==name for h in data["history"]),"Batch is closed")
    require(review_required(batch),"Request review when preparing the batch")
    context={"stageInputs":stage_inputs(root,data)} if batch["scope"]=="stage-close" else {}
    require(args.snapshot==snapshot(name,batch,context.get("stageInputs")),"Review snapshot mismatch: "+name)
    require(open_choices(root,batch["topic"])[1]==batch["items"],"Choices changed. Prepare a new batch.")
    require(not any(r["gaps"] for r in batch.get("reports",[])),
            "A review found gaps. Prepare a replacement batch with --replaces "+name)
    require(valid(args.reviewer) and args.reviewer.strip().casefold()!=batch["author"].strip().casefold(),
            "The author cannot review their own summary")
    require(valid(args.source) and valid(args.note),"Identify the discussion source and review result")
    gaps=strings(args.gap,"review gaps")
    batch.setdefault("reports",[]).append({"snapshot":args.snapshot,"reviewer":args.reviewer,
        "source":args.source,"note":args.note,"gaps":gaps,**context})
    persist(inside(root,"workflow/progress.json"),journal_text(data))
    print("Blocked by summary gaps" if gaps else "Summary checked. No owner approval granted.")

def resolve(root,data,args):
    """Persist the response first. Replay after interruption without a second vote."""
    name=identifier(args.batch)
    review=data["reviews"][name]
    require("replacedBy" not in review,"Use the replacement batch")
    verify_summary(name,review)
    if "answer" not in review:
        require(review["scope"]!="ordinary" or not large_scope(root,review["items"]),"Re-present as large")
        require(open_choices(root,review["topic"])[1]==review["items"],"Choices changed since presentation")
        if review["scope"]=="stage-close":
            policy.require_fresh(review["reports"][-1],stage_inputs(root,data),"Use status and review-summary.")
    recorded={h.get("batch") for h in data["history"]}
    for other,r in data["reviews"].items():
        if other!=name and other not in recorded and "answer" in r:
            raise ValueError("Record the saved response first: "+other)
    answer=review.get("answer")
    if args.authority is not None or args.approve or args.defer or args.reject:
        require(valid(args.authority),"Identify the owner's instruction or delegation")
        keys=strings(args.approve+args.defer+args.reject,"response",empty=False)
        require(set(keys)<={i["id"] for i in review["items"]},"Unknown item in response")
        proposed={"authority":args.authority,"approved":args.approve,
                  "deferred":args.defer,"rejected":args.reject}
        require(answer is None or answer==proposed,"Response already stored. Use a new batch.")
        answer=proposed
    require(answer is not None,"No saved response")
    require(not any(h.get("batch")==name for h in data["history"]),"Already recorded")
    edits=[]
    source=catalog(root,"decisions")
    current=decision_index(root)
    replacing=set()
    for key in answer["approved"]:
        if "supersedes" in current[key]:
            parent=current[key]["supersedes"]
            require(current[parent]["status"]=="approved" and parent not in replacing,
                    "Expected one replacement per current decision: "+parent)
            replacing.add(parent)
    for item in review["items"]:
        key=item["id"]
        state=next((s for s in ("approved","deferred","rejected") if key in answer[s]),None)
        if not state:continue
        d=source[key]
        require(current[key]["revision"]==item["revision"],"Choice changed since presentation: "+key)
        if d.get("status","proposed") not in ("proposed","settled"):
            require("answer" in review and d["status"]==state,"Choice already resolved: "+key)
        d["status"]=state
        if state=="approved":
            d.update(reviewed=item["revision"],approval="reviews/"+name)
        edits.append((inside(root,"docs/decisions/"+key+".json"),dump(d)))
    review["answer"]=answer
    persist(inside(root,"workflow/progress.json"),journal_text(data))
    for path,body in edits:persist(path,body)
    print(dump(answer))

def definitions(root):
    # Navigation, report links and implementation status can evolve independently.
    definitions = {"architecture/"+key:integrity_hash(card)
                   for key,card in catalog(root,"architecture").items()}
    for key,card in catalog(root,"development").items():
        if card.get("status") in ("APPROVED","IMPLEMENTED"):
            definitions["development/"+key]=integrity_hash({k:card.get(k) for k in
                ("id","name","description","decision","decisionRefs","supersedes")})
    return definitions


def frozen_history(data,count):
    rows=data["history"][:count]
    return integrity_hash([rows,{row["batch"]:data["reviews"][row["batch"]] for row in rows if "batch" in row}])


def receipt(batch,event):
    stage=event.get("stageReview")
    require((stage in ("open","complete")) if batch["scope"]=="stage-close" else "stageReview" not in event,
            "Incorrect stage review marker")
    return integrity_hash([batch,event.get("definitions",{}),stage])


def record_definitions(root,data,legacy):
    current=dict(legacy.get("definitions",{}))
    start=legacy.get("count",1)
    if legacy:
        require(start<=len(data["history"]) and frozen_history(data,start)==legacy["history"],
                "Changed pre-upgrade history")
    for event in data["history"][start:]:
        if "batch" in event:
            batch=data["reviews"][event["batch"]]
            verify_summary(event["batch"],batch)
            require(event.get("receipt")==receipt(batch,event),
                    "Changed or missing decision receipt: "+event["batch"])
            current.update(event.get("definitions",{}))
        else:
            require(not {"stageReview","definitions","receipt"}.intersection(event),"Progress cannot authorize changes")
    return current


def changed_definitions(root,data):
    prior=record_definitions(root,data,data.get("_legacy",{}))
    actual=definitions(root)
    return {k:actual.get(k) for k in sorted(actual.keys() | prior.keys()) if actual.get(k)!=prior.get(k)}


def verify_definition_links(root,changes,approved):
    for path,stamp in changes.items():
        section,key=path.split("/")
        card=catalog(root,section).get(key,{})
        refs={card.get("decision"),*card.get("decisionRefs",[])}
        require(stamp and refs.intersection(approved),"Unrecorded definition change: "+path)


def bind_definitions(root,data,row,batch,reply):
    changes=changed_definitions(root,dict(data,history=data["history"][:-1]))
    verify_definition_links(root,changes,reply["approved"])
    if changes:row["definitions"]=changes
    row["receipt"]=receipt(batch,row)


def coverage(root,data,decisions):
    """Only recorded, current choices with an approved destination authorize work."""
    targets={}
    for section in ("architecture","development"):
        for key,c in catalog(root,section).items():
            if section=="development" and c.get("status") not in ("APPROVED","IMPLEMENTED"):continue
            for ref in [c.get("decision")]+strings(c.get("decisionRefs",[]),key+" decisionRefs"):
                targets.setdefault(ref,[]).append((section,key,c))
    captured=set()
    errors={}
    recorded=set()
    dispositions={}
    presented=set()
    for rev,event in enumerate(data["history"][1:],1):
        batch=event.get("batch")
        if not batch:
            require(event.get("noDecisions") is True,"Missing decision disposition at r"+str(rev))
            continue
        require(batch not in recorded and "noDecisions" not in event,"Invalid checkpoint "+batch)
        recorded.add(batch)
        review=data["reviews"][batch]
        require("replacedBy" not in review,"Superseded batch "+batch)
        verify_summary(batch,review)
        if not review["items"]:
            require(review["scope"]!="ordinary" and "answer" not in review,"Invalid empty batch")
            continue
        reply=review["answer"]
        require(valid(reply["authority"]),"Missing approval source in "+batch)
        choices={i["id"]:i["revision"] for i in review["items"]}
        keys=strings(reply["approved"]+reply["deferred"]+reply["rejected"],batch,empty=False)
        require(set(keys)<=set(choices),"Unknown response in "+batch)
        if rev>=data.get("_legacy",{}).get("count",1):
            require(len(choices)==len(review["items"]),"Repeated decision item in "+batch)
            presented.update(choices)
            for key,version in choices.items():
                item=decisions.get(key,{})
                if key not in reply["approved"]:
                    require(item.get("revision")==version and item.get("topic")==review["topic"],
                            "Missing or changed presented decision: "+key)
            for state in ("approved","rejected","deferred"):
                for key in reply[state]:
                    require(key not in dispositions,"Use a new decision ID after a recorded outcome: "+key)
                    dispositions[key]=state
        for key in reply["approved"]:
            d=decisions.get(key,{})
            if d.get("status") not in ("approved","superseded") or d.get("revision")!=choices[key] or d.get("approval")!="reviews/"+batch:
                errors[key]="Missing or changed approved decision"
            elif d["status"]=="superseded":
                continue
            elif not any(section=="architecture" or rev in c.get("decisions",[]) for section,_,c in targets.get(key,[])):
                errors[key]="Missing linked architecture or development card"
            else:captured.add(key)
    for key in presented-dispositions.keys():
        if decisions.get(key,{}).get("status") not in ("settled","proposed"):
            errors[key]="Presented choice has no recorded outcome"
    for key,state in dispositions.items():
        actual=decisions.get(key,{}).get("status")
        if actual!=state and not (state=="approved" and actual=="superseded"):
            errors[key]="Missing or changed "+state+" decision"
    for name,r in data.get("reviews",{}).items():
        if "answer" in r and name not in recorded:errors["batch/"+name]="Response awaits recording"
    for key,d in decisions.items():
        if d["status"]=="approved" and key not in captured:errors.setdefault(key,"Unrecorded approval")
        if d["status"]=="needs_confirmation":errors.setdefault(key,"Changed decision needs confirmation")
    for key,links in targets.items():
        if decisions.get(key,{}).get("status")=="superseded":
            if any(section=="architecture" or c.get("decision")!=key for section,_,c in links):
                errors[key]="Update obsolete card reference"
            continue
        if key not in captured:errors.setdefault(key,"Card references an unrecorded choice")
    return captured,errors

def check_coverage(root,data):
    captured,errors=coverage(root,data,decision_index(root,data))
    require(not errors," | ".join(reason+" · "+str(k) for k,reason in errors.items()))
    require(not changed_definitions(root,data),"Unrecorded architecture or development changes")
    return captured

def decision_scope(decisions,task):
    scope={}
    for key in strings(task.get("decisionRefs",[]),task["id"]+" decisionRefs"):
        require(identifier(key) in decisions,"Unknown decision "+key)
        item=decisions[key]
        scope[key]={k:item[k] for k in ("status","outcome","scope","revision")}
        if item["status"]=="approved":scope[key]["approval"]=item["approval"]
        if item["status"]=="superseded":scope[key]["supersededBy"]=item["supersededBy"]
    return scope

def checked_behavior(root,key,decisions,captured,task=None):
    task=task or {}
    spec,issues=policy.behavior(root,key,captured,feature=task.get("feature"),refs=task.get("decisionRefs"))
    if not spec or task.get("state") in ("done","historical"):
        return spec,issues
    # A proposal can precede task IDs. Omitting it from a draft must not clear
    # a live blocker, and later proposals must not alter earlier sealed work.
    refs=spec.get("decisionRefs",[])
    for ref,choice in decisions.items():
        target=choice.get("behaviorRef")
        if target==key:
            if choice["status"] in ("proposed","settled","needs_confirmation"):
                issues.append("Behavior "+key+" has an open decision: "+ref)
            elif choice["status"]=="approved" and ref not in refs:
                issues.append("Behavior "+key+" omits approved decision: "+ref)
        elif target and (ref in refs or ref in task.get("decisionRefs",[])):
            issues.append("Decision "+ref+" is scoped to behavior "+target)
    return spec,issues

def included_inputs(root,t,cards,edges,decisions):
    # A whole-card dependency includes every field. A field dependency keeps
    # shared rules, examples and the relevant edges, plus only the named fields.
    fields={}
    whole=set()
    for ref in t["uses"]:
        key,sep,field=ref.partition(".")
        require(key in cards,"Tasks use architecture IDs only: "+ref)
        fields.setdefault(key,set())
        if sep:
            require(field in cards[key].get("fields",{}),"Unknown field "+ref)
            fields[key].add(field)
        else:
            whole.add(key)
    deps={}
    for key,names in fields.items():
        c=cards[key]
        deps[key]=c if key in whole else {**c,"fields":{n:c["fields"][n] for n in names}}
    linked=[]
    for edge in edges:
        source,dest=edge["source"],edge["target"]
        if source in fields or dest in whole:
            linked.append(edge)
        elif dest in fields:
            keep=sorted(fields[dest].intersection(edge["fields"]))
            if not edge["fields"] or keep:
                linked.append({**edge,"fields":keep})
    cases={}
    for rel in strings(t.get("caseFiles",[]),t["id"]+" caseFiles"):
        p=project_path(root,rel)
        cases[rel]=read(p) if p.suffix.lower()==".json" else p.read_text(encoding="utf-8-sig")
    return deps,linked,cases,decision_scope(decisions,t)

def verify_comparison(root,t,review,legacy=False):
    """Check declared review coverage. The independent reviewer inspects the actual delta."""
    comparison=review.get("comparison")
    require(isinstance(comparison,dict) and valid(comparison.get("base"))
            and comparison["base"]!=review["revision"],"Identify the comparison baseline for "+t["id"])
    files=set(strings(comparison.get("files"),"comparison.files",empty=False))
    require(files<=set(t["writes"]),"Review found changes beyond the task scope: "+t["id"])
    for path in files:project_path(root,path,existing=False)
    seen=set()
    by_path={path:[] for path in files}
    observations=comparison.get("observations")
    require(isinstance(observations,list) and observations,"Missing change observations for "+t["id"])
    for obs in observations:
        require(isinstance(obs,dict) and valid(obs.get("check")) and valid(obs.get("effect")),
                "Document each effect and check for "+t["id"])
        seen.update(strings(obs.get("files"),"observation.files",empty=False))
        for path in obs["files"]:
            if path in by_path:by_path[path].append(obs)
        decisions=strings(obs.get("decisionRefs",[]),"observation.decisionRefs")
        internal=valid(obs.get("internalReason"))
        require((bool(decisions)!=internal) and set(decisions)<=set(t["decisionRefs"]),
                "Link behavior to approved decisions or explain a routine internal change: "+t["id"])
    require(seen==files,"Unreviewed or unlisted files for "+t["id"]+": "+", ".join(sorted(files^seen)))

    if not legacy:
        policy.validate_effects(t["id"],t["writes"],t["tests"],t["decisionRefs"],review,by_path)

def verify_review(root,t,signature,legacy=False):
    people=[t["author"],t["reviewer"]]
    if t["route"]=="independent":people.append(t["tester"])
    require(all(valid(x) for x in people) and len({x.strip().casefold() for x in people})==len(people),
            "Review identities "+t["id"])
    review=t.get("review",{})
    done=t["state"] in ("done","historical")
    allowed=("accepted",) if done else ("accepted","changes_requested")
    require(isinstance(review,dict) and review.get("verdict") in allowed and
            review.get("snapshot")==signature and valid(review.get("revision")),
            ("Missing accepted review" if done else "Invalid review")+" for this snapshot and code revision: "+t["id"])
    accepted=review["verdict"]=="accepted"
    for field in ("implemented","additionalDecisions","deviations","ownerQuestions"):
        strings(review.get(field),t["id"]+" review."+field,empty=not (accepted and field=="implemented"))
    if accepted:
        require(set(review["additionalDecisions"])<=set(t["decisionRefs"]),
                "Review found an unlinked decision in "+t["id"])
        require(not review["deviations"] and not review["ownerQuestions"],
                "Resolve deviations and owner questions before acceptance: "+t["id"])
        if t["writes"]:verify_comparison(root,t,review,legacy)
        elif not legacy:
            policy.validate_effects(t["id"],[],t["tests"],t["decisionRefs"],review,{})
    strings(review.get("limits"),t["id"]+" review limits")
    report=project_path(root,t["evidence"])
    require(report.suffix.lower() in (".md",".txt",".json") and report.stat().st_size>0,
            "Expected a nonempty review report "+t["id"])
    policy.validate_report(report,signature,review["revision"],t["id"])

def compile_tasks(root,cards,edges,decisions,data,*,captured=None,behavior_inputs=None):
    if captured is None:captured,_=coverage(root,data,decisions)
    milestones=catalog(root,"planning/milestones")
    tasks=catalog(root,"planning/tasks")
    require(data.get("_legacy",{}).get("tasks",{}).keys()<=tasks.keys(),"Missing pre-upgrade task")
    # A previous v5 release could seal work without a behavior file. Retain the
    # exact old snapshot for replay only. The baseline and seals are verified
    # independently by replay_reviews (or by the explicit baseline import).
    old_history=set()
    for key,t in tasks.items():
        if t["state"] in ("done","historical") and "behaviorRef" not in t:
            old_history.add(key)
    if old_history and "implementationBase" in data:
        require("behaviorRequired" not in read(inside(root,BASELINE)),
                "Missing behaviorRef for completed task: "+", ".join(sorted(old_history)))
    scoped={}
    behavior_exclusions={}
    for ref,choice in decisions.items():
        if "behaviorRef" in choice and choice["status"] in ("deferred","rejected"):
            behavior_exclusions.setdefault(choice["behaviorRef"],set()).add(ref)
        for key in choice.get("taskIds",[]):
            require(key in tasks,"Unknown scoped task "+key)
            scoped.setdefault(key,{})[ref]=choice["status"]
    seen=set()
    out={}
    def walk(key):
        if key in out:return out[key]
        require(key in tasks and key not in seen,"Missing or circular task "+key)
        seen.add(key)
        t=tasks[key]
        m=milestones[t["milestone"]]
        require(t.get("size","ordinary") in ("ordinary","large"),"Invalid task size "+key)
        require(t["state"] in ("review","done","historical") or "review" not in t,"Unexpected review "+key)
        require(t["state"] in ("done","historical") or "seal" not in t.get("review",{}),"Premature review seal "+key)
        legacy=key in data.get("_legacy",{}).get("tasks",{})
        if legacy:
            require(t["state"] in ("done","historical") and
                    task_hash(t)==data["_legacy"]["tasks"][key],"Changed pre-upgrade task "+key)
        for k in ("outcome","feature","excludes","system"):
            require(valid(t[k]),"Missing "+k+" in "+key)
        for k in ("uses","writes","accept","tests","after"):
            strings(t[k],key+" "+k,k in ("after","writes"))
        for path in t["writes"]:project_path(root,path,existing=False)
        require(t["route"] in ("standard","independent") and t["state"] in ("planned","working","review","done","historical"),key)
        require(not {"availability","snapshot","pending","readiness","behavior"} & t.keys(),
                "Remove generated task fields: "+key)
        parents=[walk(pid) for pid in t["after"]]
        deps,linked,cases,scope=included_inputs(root,t,cards,edges,decisions)
        pending={k:d["status"] for k,d in scope.items() if d["status"]!="approved"}
        require(scope,"Missing decisionRefs for "+key)
        excluded=t.get("excludedDecisions",{})
        required={ref for ref,status in scoped.get(key,{}).items() if status in ("deferred","rejected")}
        linked_exclusions=behavior_exclusions.get(t.get("behaviorRef"),set())
        # A later rejection never requires editing an existing seal.
        if t["state"] not in ("done","historical"):required.update(linked_exclusions)
        require(isinstance(excluded,dict) and required<=set(excluded)<=required|linked_exclusions
                and all(valid(note) for note in excluded.values()),
                "Explain how the task excludes deferred or rejected choices: "+key)
        for ref,status in scoped.get(key,{}).items():
            if status=="approved":require(ref in scope,"Missing scoped decision "+ref+" for "+key)
            if status in ("proposed","settled","needs_confirmation"):pending[ref]=status
        for ref in scope:
            require(not decisions[ref].get("taskIds") or key in decisions[ref]["taskIds"],
                    "Task outside decision scope "+ref)
        if pending and t["state"] in ("working","review"):
            raise ValueError("Pending decisions for "+key)
        for card in deps.values():
            for ref in [card["decision"]]+card.get("decisionRefs",[]):
                if ref not in captured:pending[ref]="unrecorded"
        pending.update({k:"unrecorded" for k in scope if k not in captured and k not in pending})
        unresolved=[k+"."+n for k,c in deps.items() for n,f in c.get("fields",{}).items() if f["status"]=="open"]
        relevant={k:v for k,v in t.items() if k not in ("state","reviewed","author","tester","reviewer","evidence","review")}
        inputs=[m,relevant,deps,linked,cases,scope,[p["snapshot"] for p in parents]]
        if key not in old_history:
            spec,issues=checked_behavior(root,t.get("behaviorRef"),decisions,captured,t)
            if t["state"] in ("working","review") and issues:
                raise ValueError("Blocked behavior for "+key+" · "+" | ".join(issues))
            unresolved.extend(issues)
            inputs.append(spec)
            if behavior_inputs is not None:behavior_inputs[key]=spec
        signature=digest(inputs)
        if t["state"]=="historical":
            require(valid(t.get("reviewed")),"Missing historical snapshot: "+key)
            verify_review(root,t,t["reviewed"],legacy)
            state="HISTORICAL"
        elif not valid(m.get("approval")) or t["feature"] not in m["features"]:state="UNAUTHORIZED"
        elif pending:state="AWAITING_DECISION"
        elif unresolved:state="OPEN_INPUT"
        elif t.get("reviewed")!=signature:state="NEEDS_REVISION"
        elif any(p["availability"]!="DONE" for p in parents):state="BLOCKED"
        else:
            state={"planned":"READY","working":"IN_PROGRESS","review":"REVIEW","done":"DONE"}[t["state"]]
            if state=="DONE" or (state=="REVIEW" and t.get("review")):
                verify_review(root,t,signature,legacy)
        seen.remove(key)
        out[key]={"availability":state,"snapshot":signature,"open":unresolved,"pending":pending}
        return out[key]
    for key in tasks:walk(key)
    return tasks,out

def report_hash(root,t,legacy=False):
    report=project_path(root,t["evidence"])
    require(not inventory().tracked(t["evidence"]) or (legacy and report.suffix.lower() in (".md",".txt")),
            "Keep evidence separate from game files. Use Markdown or reports/ID.json: "+t["id"])
    return inventory().fingerprint(report)

def task_hash(t):
    # A seal covers the full submitted record, including the review, except itself.
    review={k:v for k,v in t["review"].items() if k!="seal"}
    return integrity_hash(dict(t,state="done",review=review))

def proof(root,t,order,previous,changes,legacy=False):
    report=report_hash(root,t,legacy)
    body={"order":order,"previous":previous,"report":report,"changes":changes}
    if not legacy:
        require(integrity_hash(t["review"].get("submission"))==integrity_hash(body),"Submission changed since review: "+t["id"])
    if "behaviorRef" in t:
        # Retirement freezes the old situation and outcome. Subsequent
        # proposals and decision status changes are outside that evidence.
        spec,_=policy.behavior(root,t["behaviorRef"],())
        require(spec is not None,"Missing reviewed behavior for "+t["id"])
        body["behavior"]=integrity_hash(spec)
    body["digest"]=integrity_hash([task_hash(t),body])
    return body

def replay_reviews(root,data,tasks,plan):
    base_path=inside(root,BASELINE)
    require(base_path.is_file() and data.get("implementationBase"),
            "Missing implementation baseline. Inspect MIGRATION.md before adopting the new tools.")
    baseline=read(base_path)
    previous=integrity_hash(baseline)
    require(previous==data["implementationBase"],"Changed implementation baseline. Restore the verified copy.")
    files=dict(baseline["files"])
    history=baseline["historical"]
    accepted=set(history)
    for k,item in history.items():
        t=tasks.get(k)
        require(t and t["state"] in ("done","historical") and task_hash(t)==item["task"] and report_hash(root,t,k in data.get("_legacy",{}).get("tasks",{}))==item["report"],
                "Historical task or evidence changed: "+k)
    ordered=[]
    active={}
    for k,t in tasks.items():
        if k in history:continue
        for path in t["writes"]:
            require(inventory().tracked(path),"Outside implementation inventory for "+k+": "+path)
        if t["state"] in ("done","historical"):
            seal=t.get("review",{}).get("seal")
            require(isinstance(seal,dict) and type(seal.get("order")) is int,
                    "Missing review seal for "+k+". Review the actual submission with changes ID.")
            ordered.append((seal["order"],k))
        elif plan[k]["availability"] in ("IN_PROGRESS","REVIEW"):
            for path in t["writes"]:
                require(path not in active,"Overlapping active work: "+path)
                active[path]=k
    for i,(order,key) in enumerate(sorted(ordered),1):
        t=tasks[key]
        require(order==i and set(t["after"])<=accepted,"Invalid review order for "+key)
        review=t["review"]
        seal=review["seal"]
        changes=seal.get("changes")
        declared=review.get("comparison",{}).get("files",[])
        require(isinstance(changes,dict) and set(changes)==set(declared) and set(changes)<=set(t["writes"]),
                "Review coverage differs from sealed changes: "+key)
        expected=proof(root,t,i,previous,changes,key in data.get("_legacy",{}).get("tasks",{}))
        require(seal.get("report")==expected["report"],"Changed review evidence: "+key+" · "+t["evidence"])
        require(seal==expected,"Changed task, review or receipt chain: "+key)
        for path,change in changes.items():
            require(isinstance(change,dict) and set(change)=={"before","after"} and
                    change["before"]==files.get(path) and change["before"]!=change["after"],
                    "Changed review baseline: "+path)
            if change["after"] is None:
                del files[path]
            else:
                require(isinstance(change["after"],str) and re.fullmatch("[0-9a-f]{64}",change["after"]),
                        "Invalid implementation fingerprint: "+path)
                files[path]=change["after"]
        accepted.add(key)
        previous=expected["digest"]
    actual=inventory().scan(root)
    # A nested text report accepted by the prior validator is still bound by
    # its original task and report hash. Never drop an implementation input.
    for key in data.get("_legacy",{}).get("tasks",{}):
        path=tasks[key]["evidence"]
        if path not in files and Path(path).suffix.lower() in (".md",".txt"):
            actual.pop(path,None)
    changes={p:{"before":files.get(p),"after":actual.get(p)}
             for p in sorted(actual.keys() | files.keys()) if actual.get(p)!=files.get(p)}
    return changes,active,len(ordered)+1,previous

def inspect_implementation(root,data,tasks,plan,*,strict=False,preview=None,submission_only=False):
    changes,active,order,previous=replay_reviews(root,data,tasks,plan)
    if preview is not None:
        if not preview:return {"changes":changes}
        t=tasks[identifier(preview)]
        if submission_only:
            require(plan[preview]["availability"]=="REVIEW" and "review" not in t,
                    "Capture an unreviewed submission in review state")
            require(not set(changes)-set(active),"Unassigned changes")
            actual={p:change for p,change in changes.items() if active[p]==preview}
            require(set(actual)==set(t["writes"]),"Changed files must match the exact task scope")
            return {"order":order,"previous":previous,"report":report_hash(root,t),"changes":actual}
        require(plan[preview]["availability"]=="REVIEW" and t.get("review",{}).get("verdict")=="accepted",
                "Obtain an independent accepted review for the current snapshot before sealing "+preview)
        require("seal" not in t["review"],"A preview requires an unsealed review: "+preview)
        observed=set(t["review"].get("comparison",{}).get("files",[]))
        unassigned=set(changes)-set(active)
        require(not unassigned,"Unassigned changes: "+", ".join(sorted(unassigned)))
        submission={p:change for p,change in changes.items() if active[p]==preview}
        require(observed==set(submission),
                "Compare every actual change before acceptance: "+", ".join(sorted(observed^set(submission))))
        return {"task":preview,"seal":proof(root,t,order,previous,submission),
                "otherPending":sorted(set(changes)-set(submission))}
    if strict:
        for key,t in tasks.items():
            require(t["state"]!="done" or plan[key]["availability"]=="DONE",
                    "Stale completed task: "+key+" · "+plan[key]["availability"])
    pending=set(changes) if strict else set(changes)-set(active)
    require(not pending,"Unreviewed implementation changes: "+", ".join(sorted(pending)))
    return sorted(changes)

def upgrade(root,data,journal,args):
    """Pin verified v5 history. Never regenerate an inventory or rewrite a review."""
    target=inside(root,UPSTREAM)
    require("legacyDigest" not in data and "implementationBase" in data,
            "Expected an existing v5 baseline without a prior upgrade")
    count=len(data["history"])
    require(not any("receipt" in r for r in data["history"]),"Already using current safeguards")
    recorded={r.get("batch") for r in data["history"]}
    require(all(k in recorded or "replacedBy" in b for k,b in data.get("reviews",{}).items()),
            "Finish open batches before upgrading")
    tasks=catalog(root,"planning/tasks")
    require(all(t["state"] in ("planned","done","historical") for t in tasks.values()),
            "Finish pending reviews before upgrading")
    legacy={"count":count,"history":frozen_history(data,count),"definitions":definitions(root),
            "tasks":{k:task_hash(t) for k,t in tasks.items() if t["state"]!="planned"}}
    candidate=manifest(policy.shared_state(root,SHARED),legacy)
    require(not target.exists() or read(target)==candidate,"Existing workflow metadata. Inspect MIGRATION.md")
    trial=dict(data,_legacy=legacy)
    check_coverage(root,trial)
    compile_all(root,trial,strict=True)
    token=integrity_hash([candidate,data])
    if not args.confirm:
        print(dump({"digest":token,"upstream":candidate}))
        return
    require(args.confirm==token,"Changed upgrade preview")
    if not target.exists():persist(target,dump(candidate))
    data["legacyDigest"]=integrity_hash(legacy)
    persist(journal,journal_text(data))
    print("Verified earlier receipts and preserved the implementation baseline")

def adopt_baseline(root,data,journal,args):
    """Preview a cutover on an existing, separately verified v5 project. Never reseal."""
    target=inside(root,BASELINE)
    require("implementationBase" not in data and valid(args.revision),"Baseline already set or missing revision")
    check_coverage(root,data)
    decisions=decision_index(root,data)
    cards,edges,_=compile_cards(root,decisions)
    tasks,plan=compile_tasks(root,cards,edges,decisions,data)
    development(root,data,cards,tasks,plan,decisions)
    historical={}
    for key,t in tasks.items():
        require(t["state"] in ("planned","done"),"Finish or isolate pending work before adoption: "+key)
        if t["state"]=="done":
            require(plan[key]["availability"]=="DONE" and "seal" not in t["review"],
                    "Inspect historical review before adoption: "+key)
            historical[key]={"task":task_hash(t),"report":report_hash(root,t)}
    baseline={"origin":args.revision,"files":inventory().scan(root),"historical":historical}
    token=integrity_hash(baseline)
    if not args.confirm:
        print(dump({"digest":token,"baseline":baseline}))
        return
    require(args.confirm==token,"Baseline changed since preview. Inspect the new diff.")
    # An interrupted first write is recoverable only when the exact data matches.
    if target.exists():
        require(read(target)==baseline,"Refusing to overwrite an existing implementation baseline")
    else:
        persist(target,dump(baseline))
    data["implementationBase"]=token
    persist(journal,journal_text(data))
    print("Recorded verified baseline",args.revision,token)

def handoff(data):
    require(data["format"]==MARK and data["history"],
            "Unsupported journal. Keep the existing tools and follow MIGRATION.md in the workflow checkout.")
    row=data["history"][-1]
    require(row["role"] in ROLES and valid(row["next"]) and valid(row["summary"]),"Invalid checkpoint")
    refs="".join(f"- [{p}](<{p}>)\n" for p in row["refs"])
    return (STAMP+"\n# "+data["game"]+"\n\n"+row["stage"]+" · r"+str(len(data["history"])-1)
            +" · "+row["date"]+" · game_"+row["role"]+"\n\n"+row["summary"]+
            "\n\n## Next\n\n"+row["next"]+"\n\n"+refs)

def development(root,data,cards,tasks,plan,decisions):
    """Join navigation after compiling the model and the plan. No write authority."""
    source=catalog(root,"development")
    records={}
    nav=[]
    for key,c in source.items():
        node="dev:"+key
        status=c["status"]
        require(status in ("DRAFT","APPROVED","IMPLEMENTED"),"Unknown status "+node)
        require(translated(c.get("name")) and translated(c.get("description")),"Missing bilingual text "+node)
        allowed={"id","name","description","status","refs","decisions","decision","tasks","files",
                 "tags","limits","supersedes","decisionRefs"}
        require(set(c)<=allowed,"Unsupported development fields in "+node+": "+str(sorted(set(c)-allowed)))
        refs=strings(c.get("refs",[]),node+" refs")
        links=strings(c.get("tasks",[]),node+" tasks")
        files=strings(c.get("files",[]),node+" files")
        strings(c.get("tags",[]),node+" tags")
        strings(c.get("limits",[]),node+" limits")
        revs=c.get("decisions",[])
        require(isinstance(revs,list) and all(type(n) is int and 0<=n<len(data["history"]) for n in revs)
                and len(set(revs))==len(revs),"Invalid journal revisions "+node)
        for path in files:project_path(root,path)
        require(all(t in tasks for t in links),"Unknown task in "+node)
        if status=="IMPLEMENTED":
            require(links and files,"Implementation requires tasks and source files: "+node)
        resolution={}
        if status=="DRAFT":
            require(not links and not c.get("decision") and not c.get("decisionRefs"),"Draft cannot authorize work or link a task: "+node)
        else:
            resolution=decisions.get(identifier(c.get("decision")),{})
            require(resolution.get("status") in ("approved","superseded") and revs,
                    "Expected approved decision and journal revision for "+node)
        if status=="IMPLEMENTED":
            require(any(c["decision"] in tasks[t].get("decisionRefs",[]) for t in links),
                    "No linked task implements this decision: "+node)
        proof=[]
        for t in links:
            task=tasks[t]
            item={"id":t,"availability":plan[t]["availability"],"tests":task["tests"],
                  "caseFiles":task.get("caseFiles",[])}
            if item["availability"] in ("DONE","REVIEW") and task.get("review"):
                item.update(evidence=task["evidence"],review=task["review"])
            proof.append(item)
        if status=="IMPLEMENTED":
            if any(p["availability"]!="DONE" for p in proof):
                require(any(p["availability"] in ("OPEN_INPUT","NEEDS_REVISION","BLOCKED","UNAUTHORIZED","AWAITING_DECISION","HISTORICAL")
                            for p in proof),"Unfinished implementation: "+node)
                status="NEEDS_REVISION"
        if resolution.get("status")=="superseded":
            status="NEEDS_REVISION" if c["status"]=="IMPLEMENTED" else "SUPERSEDED"
        for ref in refs:
            dest,sep,field=ref.partition(".")
            if dest.startswith("dev:"):
                require(dest[4:] in source and dest!=node and not sep,"Unresolved reference "+ref)
            else:
                require(dest in cards and (not sep or field in cards[dest].get("fields",{})),
                        "Unresolved reference "+ref)
            nav.append({"source":node,"type":"REFERENCES","target":dest,"fields":[field] if sep else []})
        if "supersedes" in c:
            prior=c["supersedes"]
            require(isinstance(prior,str) and prior.startswith("dev:") and prior!=node
                    and prior[4:] in source and source[prior[4:]]["status"]=="IMPLEMENTED",
                    "Expected previous implementation for "+node)
            nav.append({"source":node,"type":"REFERENCES","target":prior,"fields":[]})
        records[node]={**c,"kind":"development","status":status,"proof":proof,
                       "approval":resolution.get("approval"),"reason":resolution.get("rationale"),
                       "outcome":resolution.get("outcome"),"scope":resolution.get("scope"),
                       "history":[{"revision":"r"+str(n),"summary":data["history"][n]["summary"]} for n in revs]}
    for key,c in records.items():
        if "supersedes" not in c:continue
        seen={key}
        target=c
        while "supersedes" in target:
            parent=target["supersedes"]
            require(parent not in seen,"Circular replacement "+key)
            seen.add(parent)
            target=records[parent]
        prior=records[c["supersedes"]]
        if c["status"]=="IMPLEMENTED":
            require("replacedBy" not in prior,"Competing replacements for "+c["supersedes"])
            prior["replacedBy"]=key
    for c in records.values():
        if "replacedBy" in c:c["status"]="SUPERSEDED"
    return records,nav

def compile_all(root,data,*,strict=False):
    decisions=decision_index(root,data)
    cards,edges,writers=compile_cards(root,decisions)
    tasks,plan=compile_tasks(root,cards,edges,decisions,data)
    inspect_implementation(root,data,tasks,plan,strict=strict)
    model=digest([cards,edges,writers])
    dev,nav=development(root,data,cards,tasks,plan,decisions)
    graph={"format":MARK,"game":data["game"],"model":model,"cards":cards,
           "development":dev,"edges":edges+nav,"writers":writers}
    return graph,tasks,plan

def lookup(root,data,args):
    graph,tasks,plan=compile_all(root,data)
    cards={**graph["cards"],**graph["development"]}
    if args.cmd=="find":
        q=args.key.strip().casefold()
        require(q,"Empty search")
        matches=[]
        for key,c in cards.items():
            tokens=[key]+[key+"."+f for f in c.get("fields",{})]
            tokens.extend(c.get("tags",[]))
            score=0 if q in [s.casefold() for s in tokens] else 1
            if score and q not in (" ".join(tokens)+" "+dump(c)).casefold():continue
            state=c.get("status","RULE")
            matches.append((score,{"IMPLEMENTED":0,"APPROVED":1,"DRAFT":2}.get(state,3),
                            key,{"id":key,"status":state,"name":c["name"]}))
        stop=None if args.all else args.offset+args.limit
        rows=[m[-1] for m in sorted(matches)[args.offset:stop]]
        if args.index:
            writer=csv.writer(sys.stdout,lineterminator="\n")
            writer.writerow(("id","status","name"))
            for row in rows:
                writer.writerow((row["id"],row["status"],row["name"]["en"]))
            end=args.offset+len(rows)
            print(f"total={len(matches)} offset={args.offset} shown={len(rows)} "
                  f"next={end if end<len(matches) else 'none'}",file=sys.stderr)
        else:
            print(dump(rows))
        return
    k,sep,f=args.key.partition(".")
    require(k in cards and (not sep or f in cards[k].get("fields",{})),"Unknown key "+args.key)
    entry=cards[k] if not sep else cards[k]["fields"][f]
    if args.cmd=="show":
        print(dump(entry))
        return
    affected={i for i,t in tasks.items() if any(x==k or x==args.key or
                (not sep and x.partition(".")[0]==k) for x in t["uses"])}
    while True:
        more={i for i,t in tasks.items() if affected.intersection(t["after"])}-affected
        if not more:break
        affected.update(more)
    print(dump({"card":entry,"relations":[e for e in graph["edges"] if k in (e["target"],e["source"])
           and (not sep or not e["fields"] or e["source"]==k or f in e["fields"])],
           "inspect":sorted(affected),"linkedTasks":cards[k].get("tasks",[])}))

def render(root,data,*,strict=False):
    graph,_,plan=compile_all(root,data,strict=strict)
    cards=graph["cards"]
    template=inside(root,"tools/reader.html").read_text(encoding="utf-8")
    require(template.count("@@DATA@@")==1,"Invalid reader template")
    html=template.replace("@@DATA@@",dump(graph).replace("<","\\u003c"))
    lines=[STAMP,"# "+data["game"],"","Use stable IDs to read the focused source card.",""]
    for key,c in cards.items():
        lines.append(f"- [{key}](../architecture/{key}.json) — {c['name']['en']} · {c['kind']}")
    lines.extend(["","## Development","","Navigation only. A draft cannot authorize implementation.",""])
    for key,c in graph["development"].items():
        lines.append(f"- [{key}](../development/{c['id']}.json) — {c['name']['en']} · {c['status']}")
    return {"PROJECT_STATE.md":handoff(data), "Start.html":STAMP+"\n"+html,
            "docs/generated/graph.json":dump(graph), "docs/generated/plan.json":dump({"format":MARK,"tasks":plan}),
            "docs/generated/index.md":"\n".join(lines)+"\n"}

def attach_legacy(root,data):
    settings=read(inside(root,UPSTREAM))
    policy.check_shared(root,settings["shared"],SHARED)
    if "legacy" in settings:
        require(data.get("legacyDigest")==integrity_hash(settings["legacy"]),"Changed workflow cutover")
        data["_legacy"]=settings["legacy"]
    else:
        require("legacyDigest" not in data,"Missing workflow cutover")


BLOCKERS={"BLOCKED","NEEDS_REVISION","OPEN_INPUT","AWAITING_DECISION","UNAUTHORIZED"}
AVAILABILITY=BLOCKERS | {"READY","IN_PROGRESS","REVIEW","DONE","HISTORICAL"}

def previous_plan(document):
    """Treat a prior generated plan only as a display hint, never as evidence."""
    tasks=document.get("tasks")
    if not isinstance(tasks,dict):return None
    for key,row in tasks.items():
        if (not KEY.fullmatch(key) or not isinstance(row,dict)
                or set(row)!={"availability","snapshot","open","pending"}
                or not isinstance(row["availability"],str) or row["availability"] not in AVAILABILITY
                or not isinstance(row["snapshot"],str) or not re.fullmatch("[0-9a-f]{20}",row["snapshot"])
                or not isinstance(row["open"],list) or not all(map(valid,row["open"]))
                or not isinstance(row["pending"],dict) or not all(map(valid,row["pending"].values()))):
            return None
    return tasks

def brief_tasks(plan):
    groups={}
    for key in sorted(plan):
        groups.setdefault(plan[key]["availability"],[]).append(key)
    print("Tasks",len(plan),*(f"{state}={len(groups[state])}" for state in sorted(groups)))
    for state in sorted(groups.keys() & BLOCKERS):
        print(state,", ".join(groups[state]))

def brief_changes(plan,prior):
    if prior is None:
        print("Task changes unknown (no usable prior generated plan)")
        return
    delta=[]
    for key in sorted(plan.keys() | prior.keys()):
        before,after=prior.get(key),plan.get(key)
        if before==after:continue
        if before is None:
            delta.append(f"+{key} {after['availability']}")
        elif after is None:
            delta.append(f"-{key} {before['availability']}")
        else:
            old,new=before["availability"],after["availability"]
            delta.append(f"{key} {old}->{new}" if old!=new else f"{key} {new} (inputs)")
    print("Task changes",len(delta),*delta,sep=" ")

def brief_batch(root,name,batch,current,stamp):
    reports=batch.get("reports",[])
    required=review_required(batch)
    state="pending" if required else "not-required"
    if reports:
        state="reported" if reports[-1]["snapshot"]==stamp else "stale"
    promote = batch["scope"]=="ordinary" and large_scope(root,batch["items"])
    if promote:state="blocked"
    ids=",".join(item["id"] for item in batch["items"]) or "none"
    print("Unfinished batch",name,stamp,f"topic={batch['topic']} scope={batch['scope']} items={ids} review={state}")
    if promote:print("Blocked: Re-present as large")
    if reports:
        try:verify_summary(name,batch)
        except ValueError as error:print("Blocked:",error)
        for report in reports:
            for gap in report["gaps"]:print("Summary review gap:",gap)
    if "answer" in batch:
        print("Saved response",*(key+"="+",".join(batch["answer"][key])
              for key in ("approved","deferred","rejected") if batch["answer"][key]))
    elif batch["items"]!=open_choices(root,batch["topic"],current)[1]:
        print("Choices changed since presentation:",name)


def run(root,args):
    journal=inside(root,"workflow/progress.json")
    data=read(journal)
    require("_legacy" not in data,"Reserved journal metadata")
    previous=handoff(data)
    if args.cmd!="upgrade":
        require(inside(root,UPSTREAM).is_file(),"Use MIGRATION.md and upgrade for a verified v5 workspace")
        attach_legacy(root,data)
    view=inside(root,"PROJECT_STATE.md")
    if args.cmd!="build":
        require(view.read_text(encoding="utf-8")==previous,"State differs. Inspect the journal and view before rebuilding.")
    for ref in (data["history"][-1]["refs"] if args.cmd!="audit" else []):
        require(inside(root,ref).is_file(),"Missing handoff input "+ref)
    if args.cmd=="upgrade":
        return upgrade(root,data,journal,args)
    if args.cmd not in ("check","record"):
        record_definitions(root,data,data.get("_legacy",{}))
    if args.cmd in ("baseline","changes","submission"):
        if args.cmd=="baseline":
            return adopt_baseline(root,data,journal,args)
        decisions=decision_index(root,data)
        cards,edges,_=compile_cards(root,decisions)
        tasks,plan=compile_tasks(root,cards,edges,decisions,data)
        if args.key:check_coverage(root,data)
        print(dump(inspect_implementation(root,data,tasks,plan,preview=args.key,submission_only=args.cmd=="submission")))
        return
    if args.cmd=="review-mode":
        data["reviewMode"]=args.mode
        persist(journal,journal_text(data))
        print("Future summary reviews:",args.mode)
        return
    if args.cmd=="review-summary":return review_summary(root,data,args)
    if args.cmd=="present":return present(root,data,args)
    if args.cmd=="resolve":return resolve(root,data,args)
    if args.cmd=="status":
        print(previous)
        print("Summary review mode:",data.get("reviewMode","selective"))
        current=decision_index(root,data)
        recorded={row.get("batch") for row in data["history"]}
        for name,r in data.get("reviews",{}).items():
            if "replacedBy" not in r and name not in recorded:
                stamp=current_snapshot(root,data,name,r)
                if args.brief:brief_batch(root,name,r,current,stamp)
                else:print("Unfinished batch",name,stamp,dump(r))
                if review_required(r) and not r.get("reports"):print("Independent summary review pending")
        drafts=[key for key,d in current.items() if d["status"] in ("proposed","settled")]
        if drafts:print("Unresolved choices:",", ".join(drafts))
        captured,errors=coverage(root,data,current)
        if errors:print("Incomplete capture",dump(errors))
        if (root/"workflow/PENDING.md").exists():print("Read workflow/PENDING.md before proceeding.")
        cards,edges,_=compile_cards(root,current)
        tasks,plan=compile_tasks(root,cards,edges,current,data,captured=captured)
        if args.brief:
            drafts=["dev:"+key for key,d in catalog(root,"development").items() if d.get("status")=="DRAFT"]
            if len(drafts)>5:
                print("Development drafts:",len(drafts),", ".join(drafts[:5]),"… find DRAFT --index --all")
            elif drafts:print("Development drafts:",", ".join(drafts))
            brief_tasks(plan)
            stale=[k for k,t in tasks.items() if t["state"]=="done" and plan[k]["availability"]!="DONE"]
            if stale:print("Stale completed tasks:",", ".join(stale))
        changes=changed_definitions(root,data)
        if changes:print("Unrecorded definitions:",", ".join(changes))
        pending=inspect_implementation(root,data,tasks,plan)
        if pending:print("Pending implementation review:",", ".join(pending))
        return
    if args.cmd=="record":
        require(len(data["history"])-1==args.rev,"Stale revision. Reread status.")
        for path in args.ref:
            require(inside(root,path).is_file(),"Missing project reference "+path)
        data["history"].append({"date":str(date.today()),"role":args.role,"stage":args.stage,
                                "summary":args.summary,"next":args.next,"refs":args.ref})
        row=data["history"][-1]
        if args.batch:
            name=identifier(args.batch)
            batch=data["reviews"][name]
            verify_summary(name,batch)
            reply=batch.get("answer")
            if not batch["items"]:
                require(not open_choices(root,batch["topic"])[1],"Open choices exist. Prepare a new batch.")
                reply={"approved":[]}
            require(reply,"Save the response first")
            # Closing an interrupted response must account for negative answers as well.
            # Later batches can reconsider these choices without rewriting this receipt.
            current=decision_index(root,data)
            frozen={item["id"]:item["revision"] for item in batch["items"]}
            for state in ("approved","deferred","rejected"):
                for key in reply.get(state,[]):
                    actual=current.get(key,{})
                    require(actual.get("revision")==frozen[key],"Changed response item: "+key)
                    require(actual.get("status")==state,"Replay resolve "+name+" before closing: "+key)
            require(batch["scope"]!="ordinary" or not large_scope(root,batch["items"]),"Re-present as large")
            answered={k for group in ("approved","deferred","rejected") for k in reply.get(group,[])}
            remaining=[item for item in batch["items"] if item["id"] not in answered]
            require(remaining==open_choices(root,batch["topic"])[1],"Unanswered choices changed during capture")
            row["batch"]=name
            if batch["scope"]=="stage-close":
                row["stageReview"]="open" if args.keep_open else "complete"
            bind_definitions(root,data,row,batch,reply)
            row["refs"]=list(dict.fromkeys(args.ref+["docs/decisions/"+k+".json" for k in reply["approved"]]))
        else:
            row["noDecisions"]=True
        check_coverage(root,data)
        stage_review=args.batch and batch["scope"]=="stage-close"
        require(not args.keep_open or stage_review,"Use --keep-open only for a stage review")
        closing=stage_review and not args.keep_open
        _,tasks,plan=compile_all(root,data,strict=bool(closing))
        if closing:
            recorded={r.get("batch") for r in data["history"]}
            opened=any(n not in recorded and "replacedBy" not in b for n,b in data["reviews"].items())
            milestones={k for k,m in catalog(root,"planning/milestones").items()
                        if valid(m.get("approval")) and not m.get("closed")}
            active=next(iter(milestones)) if len(milestones)==1 else None
            topic=batch["topic"]
            require(not milestones or topic in milestones,"Select an approved active milestone")
            policy.validate_closure(topic,active,opened,
                any(c["status"] in ("proposed","settled") for c in current.values()),
                [s for s in ("approved","rejected","deferred") for k in reply.get(s,[])])
            # Exclude the prospective receipt. Saving a response with --keep-open remains safe.
            prior=dict(data,history=data["history"][:-1])
            policy.require_fresh(batch["reports"][-1],stage_inputs(root,prior),
                "Use status and review-summary. For a saved answer, record --keep-open and present a new stage review.")
            selected=[plan[k]["availability"] for k,t in tasks.items()
                      if t["milestone"]==topic and t["state"]!="historical"]
            require((not milestones or selected) and all(t=="DONE" for t in selected),"Unfinished tasks in "+topic)
        new=handoff(data)
        persist(journal,journal_text(data))
        persist(view,new)
        print(new)
        if args.batch:print("Approved items recorded:",len(reply["approved"]))
        return
    if args.cmd in ("find","show","impact"):
        return lookup(root,data,args)
    if args.cmd=="audit":
        broken=[]
        for n,event in enumerate(data["history"]):
            for ref in event["refs"]:
                if not inside(root,ref).is_file():
                    broken.append({"revision":"r"+str(n),"missing":ref})
        print(dump({"historicalLinks":broken}))
        return
    if args.cmd=="behavior":
        decisions=decision_index(root,data)
        captured,_=coverage(root,data,decisions)
        spec,issues=checked_behavior(root,args.key,decisions,captured)
        def lookup_task(key):
            path=inside(root,"docs/planning/tasks/"+identifier(key)+".json")
            return read(path) if path.is_file() else None
        issues.extend(policy.task_limits(spec,{k:v.get("taskIds") for k,v in decisions.items()},
                                         lookup_task,"feature"))
        if changed_definitions(root,data):issues.append("Unrecorded architecture or development changes")
        refs=[ref for ref in (spec or {}).get("decisionRefs",[]) if ref in captured]
        scope=decision_scope(decisions,{"id":args.key,"decisionRefs":refs})
        print(dump({"behavior":spec,"decisionScope":scope,"ready":not issues,"problems":issues}))
        require(not issues," | ".join(issues))
        return
    if args.cmd=="history":return decision_history(root,data,identifier(args.key))
    if args.cmd=="summary":
        topic=identifier(args.key)
        rows=[{k:d[k] for k in ("id","status","outcome","scope","impact","alternatives","rationale","approval","revision","supersedes","behaviorRef")
               if k in d and (k!="approval" or d["status"]=="approved")}
              for d in decision_index(root).values() if d["topic"]==topic and d["status"]!="superseded"]
        require(rows,"Unknown decision topic "+topic)
        by_id={row["id"]:row for row in rows}
        for key,t in catalog(root,"planning/tasks").items():
            for ref in strings(t.get("decisionRefs",[]),key+" decisionRefs"):
                if ref in by_id:by_id[ref].setdefault("tasks",[]).append(key)
        print(dump({"topic":topic,"items":rows}))
        return
    if args.cmd=="task":
        decisions=decision_index(root)
        cards,edges,_=compile_cards(root,decisions)
        behavior_inputs={}
        tasks,plan=compile_tasks(root,cards,edges,decisions,data,behavior_inputs=behavior_inputs)
        inspect_implementation(root,data,tasks,plan)
        state=plan[args.key]
        print(dump(state))
        require(state["availability"] in ("READY","IN_PROGRESS"),"No active brief")
        require(not changed_definitions(root,data),"Unrecorded architecture or development changes")
        task=tasks[args.key]
        print(dump({**task,"decisionScope":decision_scope(decisions,task),"behavior":behavior_inputs[args.key],
                    "boundary":"Preserve behavior outside the approved scope. Return new material choices to the lead."}))
        return
    if args.cmd=="check":
        captured=check_coverage(root,data)
        recorded={h.get("batch") for h in data["history"]}
        open_batches=[name for name,r in data.get("reviews",{}).items() if name not in recorded and "replacedBy" not in r]
        print("Recorded approvals:",len(captured),"| Open batches:",", ".join(open_batches) or "none")
    if args.cmd=="build":
        # A draft can preview only links to an actual response awaiting capture.
        recorded={r.get("batch") for r in data["history"]}
        pending={key for name,b in data.get("reviews",{}).items() if name not in recorded
                 for key in b.get("answer",{}).get("approved",[])}
        verify_definition_links(root,changed_definitions(root,data),pending)
    results=render(root,data,strict=args.cmd=="check")
    plan_path="docs/generated/plan.json"
    plan=json.loads(results[plan_path])["tasks"]
    prior=None
    changes=[]
    for rel,body in results.items():
        p=inside(root,rel)
        require(p.resolve()==p and (not p.exists() or p.is_file()),"Unsafe generated path "+rel)
        old=p.read_text(encoding="utf-8") if p.exists() else None
        if old==body:
            if rel==plan_path:prior=plan
            continue
        if old is not None:
            if rel.endswith(".json"):
                document=parse_json(p,old.removeprefix("\ufeff"))
                require(isinstance(document,dict) and document.get("format")==MARK,"Unmanaged file "+rel)
                if args.brief and rel==plan_path:prior=previous_plan(document)
            else:require(old.startswith(STAMP),"Unmanaged file "+rel)
        changes.append((p,body))
    if args.brief:
        brief_tasks(plan)
        brief_changes(plan,prior)
    if args.cmd=="check":
        require(not changes,"Rebuild needed for "+", ".join(p.name for p,_ in changes))
    else:
        for p,body in changes:persist(p,body)
    if not args.brief:
        for key,row in plan.items():
            print(key,row["availability"],row["snapshot"])
            for issue in row["open"]:print("  ",issue)
    graph=json.loads(results["docs/generated/graph.json"])
    print("OK",data["game"],"·",len(graph["cards"]),"architecture ·",len(graph["development"]),"development · model",graph["model"])

def main():
    for stream in (sys.stderr,sys.stdout):
        if hasattr(stream,"reconfigure"):stream.reconfigure(encoding="utf-8")
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root",type=Path,default=Path(__file__).resolve().parents[1])
    sub=ap.add_subparsers(dest="cmd",required=True)
    sub.add_parser("init").add_argument("--title",required=True)
    for name in ("status","check","build"):
        sub.add_parser(name).add_argument("--brief",action="store_true",
                help="summarize tasks and blockers, omit detailed reports")
    sub.add_parser("audit")
    sub.add_parser("submission").add_argument("key")
    sub.add_parser("upgrade").add_argument("--confirm")
    sub.add_parser("changes").add_argument("key",nargs="?",default="")
    baseline=sub.add_parser("baseline")
    baseline.add_argument("--revision",required=True)
    baseline.add_argument("--confirm")
    search=sub.add_parser("find")
    search.add_argument("key")
    search.add_argument("--index",action="store_true",help="CSV id,status,name on stdout and totals on stderr")
    search.add_argument("--offset",type=int,default=0,help="skip this many matches")
    size=search.add_mutually_exclusive_group()
    size.add_argument("--limit",type=int,choices=range(1,101),metavar="N",default=10,help="1 to 100 matches (default 10)")
    size.add_argument("--all",action="store_true",help="return all remaining matches")
    for name in ("behavior","task","impact","show","summary","history"):sub.add_parser(name).add_argument("key")
    record=sub.add_parser("record")
    record.add_argument("--keep-open",action="store_true")
    record.add_argument("--rev",type=int,required=True)
    record.add_argument("--role",choices=sorted(ROLES),required=True)
    for name in ("stage","summary","next"):record.add_argument("--"+name,required=True)
    record.add_argument("--ref",action="append",default=[])
    mode=record.add_mutually_exclusive_group(required=True)
    mode.add_argument("--batch")
    mode.add_argument("--no-decisions",action="store_true")
    show=sub.add_parser("present")
    show.add_argument("topic")
    show.add_argument("batch")
    show.add_argument("--scope",choices=("ordinary","large","stage-close"),required=True)
    show.add_argument("--author",default="lead")
    show.add_argument("--empty",action="store_true")
    show.add_argument("--review",action="store_true")
    show.add_argument("--replaces")
    sub.add_parser("review-mode").add_argument("mode",choices=("selective","all"))
    report=sub.add_parser("review-summary")
    report.add_argument("batch")
    for option in ("snapshot","reviewer","source","note"):
        report.add_argument("--"+option,required=True)
    report.add_argument("--gap",action="append",default=[])
    reply=sub.add_parser("resolve")
    reply.add_argument("batch")
    reply.add_argument("--authority")
    for choice in ("approve","defer","reject"):reply.add_argument("--"+choice,action="append",default=[])
    args=ap.parse_args()
    if args.cmd=="find" and args.offset<0:search.error("--offset must be non-negative")
    root=args.root.expanduser().resolve()
    if args.cmd=="init":
        require(root!=Path(__file__).resolve().parents[1],"Supply an explicit project --root")
        return init(root,args.title)
    if args.cmd in ("record","build","present","resolve","review-mode","review-summary") or (args.cmd in ("baseline","upgrade") and args.confirm):
        lock=inside(root,"workflow/.lead.lock")
        with lock.open("x") as f:f.write(str(os.getpid()))
        try:run(root,args)
        finally:lock.unlink(missing_ok=True)
    else:run(root,args)

if __name__=="__main__":
    try:main()
    except (OSError,ValueError,TypeError,KeyError,IndexError,AttributeError) as error:
        print("ERROR ·",error,file=sys.stderr)
        raise SystemExit(1)
