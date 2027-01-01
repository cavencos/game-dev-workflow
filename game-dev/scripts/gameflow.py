"""Optional small-project setup and local documentation builder. Python 3.9+."""
import argparse
from datetime import date
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import tempfile

ROLES = {
    "architect": "Discuss one design question, work through an example, record drafts and publish approved card changes. Keep research separate. Maintain development cards, with proposals distinct from verified behavior.",
    "researcher": "Investigate the requested question. Return dated sources, observations, uncertainty and implications. Work read-only. The lead files the note.",
    "planner": "Break the authorized outcome into testable English briefs. Check scope, dependencies, affected rules and evidence. Link the decisions needed for each task and check scenario files. Close a task only after independent review with all four lists and no outstanding deviations or owner questions. Return the linked task to the architect for a development card update.",
    "developer": "Implement one ready task inside the permitted files. Run the relevant checks. Report the exact changes, observations, gaps and revision. Report newly discovered decisions before changing the affected behavior. Never approve your own work.",
    "tester": "Derive independent expected behavior from the requirements before examining the implementation. Write only authorized tests and evidence. Report reproduction steps and outcomes.",
    "reviewer": "Review the diff, changed tests and evidence read-only against the approved baseline. Follow Implementation review in workflow/project.md. Return implemented, additionalDecisions, deviations and ownerQuestions, even when empty, with coverage limits and a verdict. Flag unauthorized behavior even when tests pass. Require independent tests on high-risk work. Never review your own work.",
}
GUIDE = """# Game development workspace

Use the current game files as the source of truth. Speak the owner's language. Use English engineering briefs and stable technical IDs. Treat this as one shared project, with no imported gameplay assumptions.

1. For a new conversation or a continuation such as «Продолжим», read PROJECT_STATE.md and any workflow/PENDING.md, then run `python3 -B tools/gameflow.py status` at the root. Resume the next action. Answer a status question without editing anything. Preserve unrelated work.
2. As lead, explicitly delegate substantive assignments to the matching game_architect, game_researcher, game_planner, game_developer, game_tester or game_reviewer profile when supported. Give only the current inputs, scope, allowed writes and expected evidence. Wait for dependent results. Coordinate one writer per file. Report back in one chat. If only solo work is available, follow the role instructions locally and leave required independent checks pending.
3. If you are a delegated specialist, follow your assignment and return evidence to the lead. Do not spawn further agents, edit the journal or declare an owner's approval.
4. See workflow/project.md for the commands, card format and delivery workflow, and workflow/design.md for game design and testing. Save individual answers in the active draft. Discuss one question at a time. Publish only the approved scope. Separate proposals, examples and active rules.
5. Regenerate the map, graph and technical documents after changes with `python3 -B tools/gameflow.py build` then `python3 -B tools/gameflow.py check`. On Windows substitute `py -3` where available. Keep generated views derived.
6. Only the lead records each meaningful checkpoint with `tools/gameflow.py record` using the current revision, summary, references and precise next step. If Python is unavailable, keep a dated pending note in workflow/PENDING.md. Reconcile it before the next record. Never require the user to start extra chats or provide role prompts. Do not package a release unless asked.
7. Use one decision process from research through release. See workflow/project.md, Decision summaries. Discuss one important question at a time. At each meaningful boundary return ONE short list of settled, proposed and deferred choices with consequences for the owner's approval. Honor explicit instructions, delegation and partial answers. A feature does not authorize unspecified behavior. Before implementing or integrating a new decision about experience, architecture, acceptance or scope, preserve current behavior and pause just the dependent work. Continue routine internal work. Never count silence, a demo or a passing review as owner approval.
8. For implementation questions use the Development section and gameflow.py find/show. Include the four lists from Implementation review in workflow/project.md in one concise task summary. Return defects to the developer. Ask only about outstanding owner choices. Separate actual behavior from owner decisions and drafts. Have the architect update the record after verification. A completed task does not imply milestone acceptance.
9. Only the lead handles private designer preferences. See workflow/project.md, Private preferences. Consult relevant confirmed preferences when proposing options. Remember explicit requests immediately. Review other candidates together after the task. Never treat a preference as authorization or copy the private record to project outputs.
"""
STAMP = "<!-- game-dev generated -->"
MARK = "game-dev/v4"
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

def read(p):
    def pairs(xs):
        require(len(xs)==len(dict(xs)),f"Duplicate JSON key in {p.name}")
        return dict(xs)
    return json.loads(p.read_text(encoding="utf-8-sig"),object_pairs_hook=pairs)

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

def init(root,title):
    require(valid(title) and len(title.splitlines())==1,"Give a one-line game title")
    home=Path(__file__).resolve().parents[1]
    require((home/"SKILL.md").is_file(),"Initialize from the installed skill")
    outputs={"AGENTS.md":GUIDE, ".codex/config.toml":
             "[agents]\nenabled = true\nmax_concurrent_threads_per_session = 3\n",
             "tools/gameflow.py":Path(__file__).read_text(encoding="utf-8"),
             "tools/preferences.py":(home/"scripts/preferences.py").read_text(encoding="utf-8"),
             "tools/reader.html":(home/"assets/reader.html").read_text(encoding="utf-8")}
    for name in ("project","design"):
        outputs["workflow/"+name+".md"]=(home/"references"/(name+".md")).read_text(encoding="utf-8")
    for role,rule in ROLES.items():
        name="game_"+role
        instructions=("You are the assigned "+role+". Read only the relevant project guide and inputs. "
                      "Do not spawn other agents. Only the lead writes checkpoints. "
                      "Report material choices outside the agreed scope with options and impact to the lead. "
                      "Preserve current behavior and continue independent work. Never approve for the owner, "
                      "access personal preferences or silently change the expected result. "+rule)
        outputs[".codex/agents/"+name+".toml"]=(
            f'name = "{name}"\ndescription = {json.dumps(rule)}\n'
            f'developer_instructions = {json.dumps(instructions)}\n')
    outputs["workflow/progress.json"]=dump({"format":MARK,"game":title,"history":[{
        "date":str(date.today()),"stage":"concept","role":"architect","summary":"Workspace initialized.",
        "next":"Use the owner's brief to identify the core player action and the smallest playable test. Ask only for a missing decision.",
        "refs":[]}]})
    root.mkdir(parents=True,exist_ok=True)
    # Never merge into another workflow. Existing engine files may coexist.
    for rel in ("AGENTS.md","AGENTS.override.md","PROJECT_STATE.md","Start.html","workflow","docs",
                ".codex","tools/workflow.py","tools/gameflow.py","tools/preferences.py","tools/reader.html"):
        p=inside(root,rel)
        require(not p.exists(),f"Existing {rel}. Use this project's own workflow.")
    made=[]
    try:
        for folder in (".codex/agents","docs/architecture","docs/development","docs/decisions","docs/research","docs/topics",
                       "docs/planning/milestones","docs/planning/tasks","docs/generated","tools","workflow"):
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

def decision_index(root):
    """Derive validity per decision so editing one item cannot invalidate its neighbors."""
    result={}
    for key,d in catalog(root,"decisions").items():
        identifier(d["topic"])
        status=d.get("status","proposed")
        require(status in ("proposed","settled","deferred","rejected","approved"),"Invalid status "+key)
        require(all(valid(d.get(k)) for k in ("outcome","scope","impact")),"Missing outcome, scope or impact "+key)
        strings(d.get("alternatives",[]),key+" alternatives")
        revision=digest({k:v for k,v in d.items() if k not in ("approval","reviewed","status")})
        if status=="approved" and (not valid(d.get("approval")) or d.get("reviewed")!=revision):
            status="needs_confirmation"
        result[key]={**d,"status":status,"revision":revision}
    return result

def decision_scope(decisions,task):
    scope={}
    for key in strings(task.get("decisionRefs",[]),task["id"]+" decisionRefs"):
        require(identifier(key) in decisions,"Unknown decision "+key)
        item=decisions[key]
        scope[key]={k:item[k] for k in ("status","outcome","scope","revision")}
        if item["status"]=="approved":scope[key]["approval"]=item["approval"]
    return scope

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

def verify_review(root,t,signature):
    people=[t["author"],t["reviewer"]]
    if t["route"]=="independent":people.append(t["tester"])
    require(all(valid(x) for x in people) and len({x.strip().casefold() for x in people})==len(people),
            "Review identities "+t["id"])
    review=t.get("review",{})
    done=t["state"]=="done"
    allowed=("accepted",) if done else ("accepted","changes_requested")
    require(isinstance(review,dict) and review.get("verdict") in allowed and
            review.get("snapshot")==signature and valid(review.get("revision")),
            ("Missing accepted review" if done else "Invalid review")+" for this snapshot and code revision: "+t["id"])
    accepted=review["verdict"]=="accepted"
    for field in ("implemented","additionalDecisions","deviations","ownerQuestions"):
        strings(review.get(field),t["id"]+" review."+field,empty=not (accepted and field=="implemented"))
    if accepted:
        require(not review["deviations"] and not review["ownerQuestions"],
                "Resolve deviations and owner questions before acceptance: "+t["id"])
    strings(review.get("limits"),t["id"]+" review limits")
    report=project_path(root,t["evidence"])
    require(report.suffix.lower() in (".md",".txt",".json") and report.stat().st_size>0,
            "Expected a nonempty review report "+t["id"])
    body=report.read_text(encoding="utf-8-sig")
    require(signature in body and review["revision"] in body,
            "Review evidence must identify the task snapshot and code revision: "+t["id"])

def compile_tasks(root,cards,edges,decisions):
    milestones=catalog(root,"planning/milestones")
    tasks=catalog(root,"planning/tasks")
    seen=set()
    out={}
    def walk(key):
        if key in out:return out[key]
        require(key in tasks and key not in seen,"Missing or circular task "+key)
        seen.add(key)
        t=tasks[key]
        m=milestones[t["milestone"]]
        for k in ("outcome","feature","excludes","system"):
            require(valid(t[k]),"Missing "+k+" in "+key)
        for k in ("uses","writes","accept","tests","after"):
            strings(t[k],key+" "+k,k in ("after","writes"))
        for path in t["writes"]:project_path(root,path,existing=False)
        require(t["route"] in ("standard","independent") and t["state"] in ("planned","working","review","done"),key)
        parents=[walk(pid) for pid in t["after"]]
        deps,linked,cases,scope=included_inputs(root,t,cards,edges,decisions)
        pending={k:d["status"] for k,d in scope.items() if d["status"]!="approved"}
        unresolved=[k+"."+n for k,c in deps.items() for n,f in c.get("fields",{}).items() if f["status"]=="open"]
        relevant={k:v for k,v in t.items() if k not in ("state","reviewed","author","tester","reviewer","evidence","review")}
        signature=digest([m,relevant,deps,linked,cases,scope,[p["snapshot"] for p in parents]])
        if not valid(m.get("approval")) or t["feature"] not in m["features"]:state="UNAUTHORIZED"
        elif pending:state="AWAITING_DECISION"
        elif unresolved:state="OPEN_INPUT"
        elif t.get("reviewed")!=signature:state="NEEDS_REVISION"
        elif any(p["availability"]!="DONE" for p in parents):state="BLOCKED"
        else:
            state={"planned":"READY","working":"IN_PROGRESS","review":"REVIEW","done":"DONE"}[t["state"]]
            if state=="DONE" or (state=="REVIEW" and t.get("review")):
                verify_review(root,t,signature)
        seen.remove(key)
        out[key]={"availability":state,"snapshot":signature,"open":unresolved,"pending":pending}
        return out[key]
    for key in tasks:walk(key)
    return tasks,out

def handoff(data):
    require(data["format"]==MARK and data["history"],"Unknown journal")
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
                 "tags","limits","supersedes"}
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
            require(not links and not c.get("decision"),"Draft cannot authorize work or link a task: "+node)
        else:
            resolution=decisions.get(identifier(c.get("decision")),{})
            require(resolution.get("status")=="approved" and revs,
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
                require(any(p["availability"] in ("OPEN_INPUT","NEEDS_REVISION","BLOCKED","UNAUTHORIZED","AWAITING_DECISION")
                            for p in proof),"Unfinished implementation: "+node)
                status="NEEDS_REVISION"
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

def compile_all(root,data):
    decisions=decision_index(root)
    cards,edges,writers=compile_cards(root,decisions)
    tasks,plan=compile_tasks(root,cards,edges,decisions)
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
        print(dump([m[-1] for m in sorted(matches)[:args.limit]]))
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

def render(root,data):
    graph,_,plan=compile_all(root,data)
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

def run(root,args):
    journal=inside(root,"workflow/progress.json")
    data=read(journal)
    previous=handoff(data)
    view=inside(root,"PROJECT_STATE.md")
    if args.cmd!="build":
        require(view.read_text(encoding="utf-8")==previous,"State differs. Inspect the journal and view before rebuilding.")
    for ref in (data["history"][-1]["refs"] if args.cmd!="audit" else []):
        require(inside(root,ref).is_file(),"Missing handoff input "+ref)
    if args.cmd=="status":
        print(previous)
        if (root/"workflow/PENDING.md").exists():print("Read workflow/PENDING.md before proceeding.")
        return
    if args.cmd=="record":
        require(len(data["history"])-1==args.rev,"Stale revision. Reread status.")
        for path in args.ref:
            require(inside(root,path).is_file(),"Missing project reference "+path)
        data["history"].append({"date":str(date.today()),"role":args.role,"stage":args.stage,
                                "summary":args.summary,"next":args.next,"refs":args.ref})
        new=handoff(data)
        persist(journal,dump(data))
        persist(view,new)
        print(new)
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
    if args.cmd=="summary":
        topic=identifier(args.key)
        rows=[{k:d[k] for k in ("id","status","outcome","scope","impact","alternatives","rationale","approval","revision")
               if k in d and (k!="approval" or d["status"]=="approved")}
              for d in decision_index(root).values() if d["topic"]==topic]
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
        tasks,plan=compile_tasks(root,cards,edges,decisions)
        state=plan[args.key]
        print(dump(state))
        require(state["availability"] in ("READY","IN_PROGRESS"),"No active brief")
        task=tasks[args.key]
        print(dump({**task,"decisionScope":decision_scope(decisions,task),
                    "boundary":"Preserve behavior outside the approved scope. Return new material choices to the lead."}))
        return
    results=render(root,data)
    changes=[]
    for rel,body in results.items():
        p=inside(root,rel)
        old=p.read_text(encoding="utf-8") if p.exists() else None
        if old==body:continue
        if old is not None:
            owned=read(p).get("format")==MARK if rel.endswith(".json") else old.startswith(STAMP)
            require(owned,"Unmanaged file "+rel)
        changes.append((p,body))
    if args.cmd=="check":
        require(not changes,"Rebuild needed for "+", ".join(p.name for p,_ in changes))
    else:
        for p,body in changes:persist(p,body)
    plan=json.loads(results["docs/generated/plan.json"])["tasks"]
    for key,row in plan.items():print(key,row["availability"],row["snapshot"])
    graph=json.loads(results["docs/generated/graph.json"])
    print("OK",data["game"],"·",len(graph["cards"]),"architecture ·",len(graph["development"]),"development · model",graph["model"])

def main():
    for stream in (sys.stderr,sys.stdout):
        if hasattr(stream,"reconfigure"):stream.reconfigure(encoding="utf-8")
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root",type=Path,default=Path(__file__).resolve().parents[1])
    sub=ap.add_subparsers(dest="cmd",required=True)
    sub.add_parser("init").add_argument("--title",required=True)
    for name in ("status","check","build","audit"):sub.add_parser(name)
    search=sub.add_parser("find")
    search.add_argument("key")
    search.add_argument("--limit",type=int,choices=range(1,101),default=10)
    for name in ("task","impact","show","summary"):sub.add_parser(name).add_argument("key")
    record=sub.add_parser("record")
    record.add_argument("--rev",type=int,required=True)
    record.add_argument("--role",choices=sorted(ROLES),required=True)
    for name in ("stage","summary","next"):record.add_argument("--"+name,required=True)
    record.add_argument("--ref",action="append",default=[])
    args=ap.parse_args()
    root=args.root.expanduser().resolve()
    if args.cmd=="init":
        require(root!=Path(__file__).resolve().parents[1],"Supply an explicit project --root")
        return init(root,args.title)
    if args.cmd in ("record","build"):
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
