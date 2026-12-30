#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Bounded #9 native constraint regression. Explicitly UNPROVED, never a theorem."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import time

LIBS = [
    'core=library/core/src/lib.u',
    'os=library/os/src/lib.u,core',
    'access=library/access/src/lib.u,core,os',
    'heap=library/heap/src/lib.u,core,os,access',
    'global=library/global/src/lib.u,core',
    'alloc=library/alloc/src/lib.u,core,global',
    'std=library/std/src/lib.u,core,access,alloc,global,heap,os',
]
GOOD = 'reject\naccept 1\naccept 18\naccept 60\nreject\n'
CASES = {
    'healthy': ('units >= 1 && units <= 60', 'units', '', GOOD, None),
    'swapped': ('units >= 1 && units <= 60', '9', '', 'reject\naccept 9\naccept 9\naccept 9\nreject\n', 'U0905'),
    'unguarded': ('units >= 1', 'units', '', 'reject\naccept 1\naccept 18\naccept 60\naccept 61\n', 'U0903'),
    'unauthorized': ('units >= 1 && units <= 60', 'units', 'fn other(units: u32) -> Parcel { Parcel { units: units } }\n', GOOD, 'U0901'),
}

def source(name, annotated):
    guard, value, extra, _, _ = CASES[name]
    attrs = '#[issued_by(accept_units)]\n#[value_from(units)]\n#[bounded(1, 60)]\n' if annotated else ''
    return f'''// SPDX-License-Identifier: Apache-2.0
#[derive(Drop)]
{attrs}struct Parcel {{ units: u32 }}
fn accept_units(units: u32) -> Option<Parcel> {{
    if {guard} {{ Some(Parcel {{ units: {value} }}) }} else {{ None }}
}}
{extra}fn check(n: u32) {{
    match accept_units(n) {{
        Some(p) => {{ println!("accept {{}}", p.units); }}
        None => {{ println!("reject"); }}
    }}
}}
#[unconfined]
fn main() {{ check(0); check(1); check(18); check(60); check(61); }}
'''

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def invoke(argv, cwd, prefix, timeout):
    started = time.monotonic()
    try:
        p = subprocess.run(argv, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=timeout, check=False)
        rc, out, err = p.returncode, p.stdout, p.stderr
    except subprocess.TimeoutExpired as e:
        rc, out, err = 124, e.stdout or b'', e.stderr or b''
    prefix.with_suffix('.stdout').write_bytes(out)
    prefix.with_suffix('.stderr').write_bytes(err)
    return {'argv': [str(x) for x in argv], 'exit': rc, 'seconds': round(time.monotonic()-started, 6), 'stdout_sha256': hashlib.sha256(out).hexdigest(), 'stderr_sha256': hashlib.sha256(err).hexdigest()}, out, err

def main():
    a = argparse.ArgumentParser()
    a.add_argument('--compiler', required=True, type=Path)
    a.add_argument('--rattle-root', required=True, type=Path)
    a.add_argument('--output', required=True, type=Path)
    a.add_argument('--mode', required=True, choices=['baseline', 'candidate'])
    args = a.parse_args()
    compiler, root, out = args.compiler.resolve(), args.rattle_root.resolve(), args.output.resolve()
    out.mkdir(parents=True, exist_ok=False)
    rows=[]
    for annotated in ([False] if args.mode=='baseline' else [False,True]):
        for name,(_,_,_,plain_expected,diag) in CASES.items():
            case=('annotated-' if annotated else 'legacy-')+name
            d=out/case;d.mkdir(); p=d/'main.u';p.write_text(source(name,annotated),encoding='utf-8'); exe=d/'probe'
            cmd=[str(compiler),'build','--unproved','--threads','2','--crate-name','issue9_probe','--output',str(exe),'--library-crates','core,os,access,heap,global,alloc,std',*LIBS,'issue9_probe='+str(p)+',core,std']
            build,_,err=invoke(cmd,root,d/'build',90)
            rejection=annotated and diag is not None
            art=exe.is_file() and not exe.is_symlink()
            row={'case':case,'source_sha256':sha(p),'build':build,'artifact_exists':art,'proof_status':'UNPROVED','expected':'REJECT '+diag if rejection else 'RUN_EXPECTED_OUTPUT'}
            if rejection:
                row['passed']=build['exit']==1 and not art and bool(re.search(rb'\b'+diag.encode()+rb'\b',err))
            elif build['exit']==0 and art:
                run,stdout,_=invoke([str(exe)],d,d/'run',15)
                row.update({'artifact_sha256':sha(exe),'run':run,'expected_stdout':plain_expected,'actual_stdout':stdout.decode('utf-8',errors='replace'),'passed':run['exit']==0 and stdout==plain_expected.encode()})
            else:
                row['passed']=False
            rows.append(row)
            print(json.dumps({'case':case,'compile_exit':build['exit'],'passed':row['passed'],'proof_status':'UNPROVED','expected':row['expected']},ensure_ascii=False),flush=True)
    summary={'mode':args.mode,'compiler_sha256':sha(compiler),'proof_status':'UNPROVED','passed':sum(r['passed'] for r in rows),'total':len(rows),'records':rows}
    (out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n',encoding='utf-8')
    print(f"{args.mode}: {summary['passed']}/{summary['total']}; no application theorem")
    return 0 if all(r['passed'] for r in rows) else 1

if __name__=='__main__':
    raise SystemExit(main())
