"""Private designer guidance. Never part of the project's build or decision index."""
import argparse
from datetime import date
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import tempfile

def check(ok,message):
    if not ok:
        raise ValueError(message)

def save(path,data):
    if not data["confirmed"] and not data["pending"]:
        path.unlink(missing_ok=True)
        return
    with tempfile.NamedTemporaryFile(dir=path.parent,delete=False,mode="w",encoding="utf-8") as file:
        json.dump(data,file,ensure_ascii=False,indent=2,sort_keys=True)
        file.write("\n")
    try:
        os.replace(file.name,path)
    finally:
        Path(file.name).unlink(missing_ok=True)

def main():
    for s in (sys.stderr,sys.stdout):
        if hasattr(s,"reconfigure"):s.reconfigure(encoding="utf-8")
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root",type=Path,default=Path(__file__).resolve().parents[1])
    ap.add_argument("--shared",action="store_true",help="Only on explicit request across games for this local user")
    cmds=ap.add_subparsers(dest="action",required=True)
    view=cmds.add_parser("list")
    view.add_argument("--pending",action="store_true")
    view.add_argument("--topic")
    for action in ("propose","remember","accept","reject","forget"):
        cmd=cmds.add_parser(action)
        cmd.add_argument("key")
        if action in ("propose","remember"):
            cmd.add_argument("--topic",required=True)
            cmd.add_argument("--text",required=True)
            cmd.add_argument("--reason")
            cmd.add_argument("--exception")
    a=ap.parse_args()
    root=a.root.expanduser().resolve()
    check(root.is_dir(),"Missing project root")
    directory=Path(os.environ.get("GAME_DEV_PRIVATE_DIR",Path.home()/".game-dev"/"preferences")).expanduser()
    check(directory.is_absolute() and not directory.is_symlink(),"Choose a private absolute folder")
    directory=directory.resolve()
    check(root!=directory and root not in directory.parents,"Private store must be outside the project")
    name="shared" if a.shared else hashlib.sha256(os.fsencode(os.path.normcase(str(root)))).hexdigest()
    path=directory/(name+".json")
    check(not path.is_symlink(),"Refusing a linked preference file")
    def load():
        return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {"confirmed":{},"pending":{}}
    if a.action=="list":
        items=load()["pending" if a.pending else "confirmed"]
        print(json.dumps({k:v for k,v in items.items() if not a.topic or a.topic==v["topic"]},
                         ensure_ascii=False,indent=2,sort_keys=True))
        return
    key=a.key
    check(re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]*",key),"Expected a stable preference ID")
    directory.mkdir(mode=0o700,parents=True,exist_ok=True)
    lock=path.with_suffix(".lock")
    with lock.open("x") as f:f.write(str(os.getpid()))
    try:
        data=load()
        confirmed,pending=data["confirmed"],data["pending"]
        if a.action in ("propose","remember"):
            check(a.topic.strip() and a.text.strip(),"Expected topic and preference")
            entry={k:getattr(a,k).strip() for k in ("topic","text","reason","exception") if getattr(a,k)}
            entry["updated"]=str(date.today())
            if a.action=="propose":pending[key]=entry
            else:
                confirmed[key]=entry
                pending.pop(key,None)
        elif a.action in ("accept","reject"):
            check(key in pending,"No such candidate")
            item=pending.pop(key)
            if a.action=="accept":confirmed[key]={**item,"updated":str(date.today())}
        else:
            check(key in pending or key in confirmed,"No such preference")
            confirmed.pop(key,None)
            pending.pop(key,None)
        save(path,data)
        print(a.action,key)
    finally:
        lock.unlink(missing_ok=True)

if __name__=="__main__":
    try:main()
    except (OSError,ValueError,TypeError,KeyError,AttributeError) as error:
        print("ERROR ·",error,file=sys.stderr)
        raise SystemExit(1)
