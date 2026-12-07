#!/usr/bin/env python3
"""Classify source-like files in N+ Recomp 3.7.0 Windows ZIP without extraction."""
from __future__ import annotations
import argparse, collections, hashlib, json, sys, zipfile
from pathlib import Path, PurePosixPath

EXPECTED = "7d330c3b780a0c844e2fef2215913bd739e33214234d395a262cfd84b8c80136"
EXTS = {".py", ".pyi", ".c", ".h", ".cc", ".cpp", ".cxx", ".hpp",
        ".cs", ".qml", ".js", ".ts", ".sh", ".bat", ".ps1", ".cmake",
        ".mk", ".in", ".patch", ".ui", ".qrc", ".pro", ".pri", ".rc"}
EXCLUDE_GROUPS = {"_internal", "engine-variants"}

def sha256(p):
    h=hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda:f.read(8*1024*1024),b""):
            h.update(b)
    return h.hexdigest()

def strings(obj, path="$"):
    if isinstance(obj, dict):
        for k,v in obj.items():
            yield from strings(v, f"{path}.{k}")
    elif isinstance(obj, list):
        for n,v in enumerate(obj):
            yield from strings(v, f"{path}[{n}]")
    elif isinstance(obj, str):
        yield path, obj

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("archive",type=Path)
    ap.add_argument("--out",type=Path,default=Path("NPLUS_370_SOURCE_LAYOUT.txt"))
    a=ap.parse_args()
    zpath=a.archive.expanduser()
    if not zpath.is_file():
        print(f"ERROR: archive not found: {zpath}",file=sys.stderr); return 2
    digest=sha256(zpath)
    if digest!=EXPECTED:
        print(f"SHA-256 mismatch: {digest}",file=sys.stderr); return 3

    out=[
        "N+ RECOMP 3.7.0 — SOURCE LAYOUT CLASSIFICATION",
        f"ZIP: {zpath.name}",f"SHA-256: {digest} MATCH",
        "Read-only; no extraction or execution.",""
    ]
    with zipfile.ZipFile(zpath) as z:
        infos=[i for i in z.infolist() if not i.is_dir()]
        manifest_names=[i.filename for i in infos if PurePosixPath(i.filename).name.lower()=="source-manifest.json"]
        out += [f"ZIP files: {len(infos)}",f"Manifest files: {len(manifest_names)}",""]
        if manifest_names:
            for name in manifest_names:
                raw=z.read(name)
                out.append(f"MANIFEST: {name} ({len(raw)} bytes)")
                try:
                    obj=json.loads(raw.decode("utf-8-sig"))
                    if isinstance(obj,dict):
                        out.append("TOP-LEVEL JSON KEYS: "+", ".join(map(str,obj.keys())))
                    elif isinstance(obj,list):
                        out.append(f"TOP-LEVEL JSON TYPE: list ({len(obj)} entries)")
                    else:
                        out.append(f"TOP-LEVEL JSON TYPE: {type(obj).__name__}")
                    vals=list(strings(obj))
                    pathlike=[]
                    for where,value in vals:
                        low=value.lower().replace("\\","/")
                        if ("/" in low or low.endswith(tuple(EXTS))) and len(value)<1000:
                            pathlike.append((where,value))
                    out.append(f"PATH-LIKE STRING VALUES: {len(pathlike)}")
                    for where,value in pathlike[:400]:
                        out.append(f"  {where}: {value}")
                except Exception as e:
                    out.append(f"MANIFEST JSON PARSE ERROR: {type(e).__name__}: {e}")
                out.append("")

        groups=collections.Counter()
        group_ext=collections.defaultdict(collections.Counter)
        candidates=[]
        outside=[]
        keyword_hits=[]
        for i in infos:
            p=PurePosixPath(i.filename.replace("\\","/"))
            parts=[x for x in p.parts if x not in ("",".")]
            if not parts: continue
            rel=parts[1:] if parts[0].lower()=="n-plus-recomp" else parts
            if not rel: continue
            group=rel[0]
            groups[group]+=1
            ext=p.suffix.lower()
            if ext in EXTS:
                group_ext[group][ext]+=1
                candidates.append((i.filename,i.file_size,group))
                if group not in EXCLUDE_GROUPS:
                    outside.append((i.filename,i.file_size,group))
            low=i.filename.lower()
            if any(k in low for k in ("porter","nxnative","packaging","renderer","gfx_vk","gfx-vk","/dm/","source-manifest")):
                keyword_hits.append((i.filename,i.file_size))

        out += ["TOP-LEVEL GROUP FILE COUNTS:"]
        for g,n in sorted(groups.items(),key=lambda x:(-x[1],x[0])):
            out.append(f"  {g}: {n}")
        out += ["","SOURCE-LIKE EXTENSIONS BY GROUP:"]
        for g in sorted(group_ext):
            out.append(f"  [{g}] total={sum(group_ext[g].values())}")
            out.extend(f"    {e}: {n}" for e,n in group_ext[g].most_common())
        out += ["",f"SOURCE-LIKE FILES TOTAL: {len(candidates)}",
                f"SOURCE-LIKE FILES OUTSIDE _internal/engine-variants: {len(outside)}",
                "CANDIDATES OUTSIDE PACKAGED RUNTIMES:"]
        for name,size,g in sorted(outside):
            out.append(f"  {size:>12}  {name}")
        out += ["",f"KEYWORD PATH MATCHES: {len(keyword_hits)}"]
        for name,size in sorted(keyword_hits):
            out.append(f"  {size:>12}  {name}")
    a.out.expanduser().write_text("\n".join(out)+"\n",encoding="utf-8")
    print("\n".join(out[:45]))
    print(f"\nFull report: {a.out.expanduser()}")
    return 0

if __name__=="__main__":
    raise SystemExit(main())
