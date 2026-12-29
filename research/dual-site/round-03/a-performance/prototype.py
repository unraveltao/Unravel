#!/usr/bin/env python3
"""Round03: isolated receipt gate, not a compiler patch or proof checker.

Run under WSL Linux with the pinned, existing Blood 0.0.25 toolchain. The
single trusted local process owns all temporary state. Hashes detect changed
inputs/artefacts, not hostile same-UID rewriting, concurrent TOCTOU, or a
malicious compiler. Only explicit UNPROVED smoke runs are accepted.
"""
import argparse, csv, hashlib, json, os, pathlib as P, platform, re, shutil, subprocess as S, tempfile as T, time, uuid
MAX=2**32-1
PIN='1b4f8035447afe307ce1c48239579948ddab8b0014e09f44661e7eafd63192de'
ORACLE='0537cadc8a0ef065e6b991dbeadca56759181f543031417fac4eec9ec25389bc'
FLAGS=['build','--opt','2']
LABEL='UNPROVED'
def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def canon(o):return json.dumps(o,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()
def fingerprint(o):return hashlib.sha256(canon(o)).hexdigest()
def manifest(root):
    out={}
    for p in sorted(root.rglob('*')):
        if p.is_symlink():raise ValueError('symlink source unsupported')
        if p.is_file():
            k=p.relative_to(root).as_posix()
            out[k]=digest(p)
        elif not p.is_dir():raise ValueError('unsupported source path')
    if not out or 'package.blood' not in out:raise ValueError('missing source manifest')
    return out
def atomic_json(path,value):
    # Unique temp sibling, fsync before atomic replace. No partial current receipt.
    tmp=path.parent/('.'+path.name+'.'+uuid.uuid4().hex+'.tmp')
    with tmp.open('xb') as f:
        f.write(json.dumps(value,indent=2,sort_keys=True).encode()+b'\n');f.flush();os.fsync(f.fileno())
    os.replace(tmp,path)
    fd=os.open(path.parent,os.O_RDONLY|os.O_DIRECTORY)
    try:os.fsync(fd)
    finally:os.close(fd)
class Denied(Exception):pass
class Gate:
    def __init__(self,root,blood,compiler_version,env,evidence):
        self.root=root.resolve();self.blood=blood.resolve();self.version=compiler_version;self.env=env;self.evidence=evidence
        self.stages=self.root/'attempts';self.stages.mkdir()
        self.objects=self.root/'objects';self.objects.mkdir()
        self.current=self.root/'current.json';self.jobs=[];self.runs=[]
        self.cpu=min(os.sched_getaffinity(0))
        self.linkers={}
        for name in ('clang','ld'):
            s=shutil.which(name,path=env['PATH'])
            if s:
                p=P.Path(s).resolve()
                self.linkers[name]={'sha256':digest(p),'name':p.name}
    def request(self,pkg,flags,proof):
        if proof!=LABEL:raise Denied('UNSUPPORTED_OR_UNKNOWN_PROOF')
        if list(flags)!=FLAGS:raise Denied('FLAGS_NOT_AUTHORIZED')
        if digest(self.blood)!=PIN:raise Denied('COMPILER_CHANGED')
        m=manifest(pkg)
        req={'schema':'blood-receipt-request/v1','source_manifest':m,'source_sha256':fingerprint(m),'compiler_sha256':PIN,'compiler_version':self.version,'linker_tools':self.linkers,'target':platform.system()+'-'+platform.machine(),'flags':flags,'proof_state':proof}
        return req,fingerprint(req)
    def write(self,r):atomic_json(self.current,r)
    def build(self,pkg,flags=FLAGS,proof=LABEL):
        req,key=self.request(pkg,flags,proof)
        n=uuid.uuid4().hex
        stage=self.stages/n;stage.mkdir();tmp=stage/'app'
        db=stage/'db';db.mkdir()
        # Pending is current *before* launching: a previous accepted result is revoked.
        pending={'schema':'blood-build-receipt/v1','attempt':n,'state':'PENDING','request_id':key,'request':req}
        self.write(pending)
        # Fresh isolated database. Existing caller-specific HOME/XDG remain disposable.
        argv=[str(self.blood),'--db',str(db),*flags,'-o',str(tmp)]
        tf=self.evidence/f'build-{n}.time'
        args=['/usr/bin/time','-v','-o',str(tf),'taskset','-c',str(self.cpu),*argv]
        t=time.monotonic()
        try:
            p=S.run(args,cwd=pkg,env=self.env,capture_output=True,timeout=45)
            rc=p.returncode;stdout=p.stdout.decode(errors='replace');stderr=p.stderr.decode(errors='replace')
        except S.TimeoutExpired as exc:
            rc='TIMEOUT';stdout=(exc.stdout or b'').decode(errors='replace');stderr=(exc.stderr or b'').decode(errors='replace')
        run={'attempt':n,'argv':argv,'cwd':str(pkg),'stage_output':str(tmp),'request_id':key,'exit':rc,'stdout':stdout,'stderr':stderr,'seconds':round(time.monotonic()-t,6)}
        self.jobs.append(run);atomic_json(self.evidence/f'build-{n}.json',run)
        # No validated receipt if failed process, missing/invalid artifact, or source changed.
        why=None
        if rc!=0:why='BUILD_REJECTED'
        else:
            try:
                if self.request(pkg,flags,proof)[1]!=key:why='INPUT_CHANGED_DURING_BUILD'
            except (Denied,ValueError,OSError):why='INPUT_UNREADABLE_AFTER_BUILD'
            if why is None:
                if not tmp.is_file() or tmp.is_symlink():why='NO_CURRENT_ARTIFACT'
                elif tmp.read_bytes()[:4]!=b'\x7fELF':why='ARTIFACT_NOT_ELF'
        if why:
            r=pending|{'state':'REJECTED','build_exit':rc,'reason':why,'stage_artifact_exists':tmp.is_file()}
            self.write(r);return r
        d=self.objects/n;d.mkdir();app=d/'app'
        original=digest(tmp);os.replace(tmp,app)
        with app.open('rb') as f:os.fsync(f.fileno())
        fd=os.open(d,os.O_RDONLY|os.O_DIRECTORY)
        try:os.fsync(fd)
        finally:os.close(fd)
        if digest(app)!=original:
            r=pending|{'state':'REJECTED','build_exit':rc,'reason':'ARTIFACT_CHANGED_BEFORE_PUBLISH'}
            self.write(r);return r
        r=pending|{'state':'ACCEPTED','build_exit':0,'artifact':str(app.relative_to(self.root)),'artifact_sha256':original,'artifact_bytes':app.stat().st_size}
        self.write(r);return r
    def authorize(self,pkg,flags=FLAGS,proof=LABEL):
        req,key=self.request(pkg,flags,proof)
        if not self.current.is_file() or self.current.is_symlink():raise Denied('NO_CURRENT_RECEIPT')
        try:r=json.loads(self.current.read_bytes())
        except (ValueError,OSError):raise Denied('RECEIPT_UNREADABLE')
        if r.get('schema')!='blood-build-receipt/v1' or r.get('state')!='ACCEPTED' or r.get('build_exit')!=0:raise Denied('NO_CURRENT_ACCEPTED_BUILD')
        if r.get('request',{}).get('proof_state')!=LABEL:raise Denied('RECEIPT_PROOF_UNKNOWN_OR_WRONG')
        if r.get('request_id')!=key or r.get('request')!=req:raise Denied('STALE_REQUEST_FINGERPRINT')
        n=r.get('attempt')
        if not isinstance(n,str) or re.fullmatch('[0-9a-f]{32}',n) is None:raise Denied('INVALID_ATTEMPT_ID')
        expected=f'objects/{n}/app'
        if r.get('artifact')!=expected:raise Denied('UNEXPECTED_ARTIFACT_PATH')
        app=self.root/expected
        if app.is_symlink() or app.parent.is_symlink() or app.parent.parent.is_symlink() or not app.is_file():raise Denied('MISSING_OR_SYMLINK_ARTIFACT')
        if app.resolve().parent.parent!=self.objects.resolve():raise Denied('ARTIFACT_ESCAPES_STORE')
        if app.stat().st_size!=r.get('artifact_bytes') or digest(app)!=r.get('artifact_sha256'):raise Denied('ARTIFACT_DIGEST_MISMATCH')
        return r,app
    def run(self,pkg,flags=FLAGS,proof=LABEL):
        r,app=self.authorize(pkg,flags,proof)
        # No old binary passed to subprocess until current receipt/inputs are checked.
        cmd=['taskset','-c',str(self.cpu),'bwrap','--die-with-parent','--unshare-all','--clearenv','--ro-bind','/usr','/usr','--ro-bind','/lib','/lib','--ro-bind','/lib64','/lib64','--ro-bind',str(app),'/app','--','/app']
        t=time.monotonic();x=S.run(cmd,cwd=pkg,env=self.env,capture_output=True,timeout=10)
        q={'attempt':r['attempt'],'request_id':r['request_id'],'artifact_sha256':digest(app),'proof_state':proof,'argv':cmd,'exit':x.returncode,'stdout':x.stdout.decode(errors='replace'),'stderr':x.stderr.decode(errors='replace'),'seconds':round(time.monotonic()-t,6)}
        self.runs.append(q);atomic_json(self.evidence/f'run-{len(self.runs)}.json',q);return q
def read_tree(p):
    q={x.relative_to(p).as_posix():x.read_bytes() for x in p.rglob('*') if x.is_file() and x.name!='MANIFEST.json'}
    m=json.loads((p/'MANIFEST.json').read_bytes())
    assert {k:hashlib.sha256(v).hexdigest() for k,v in q.items()}==m['files']
    return q
def write_tree(pkg,tree):
    for key,v in tree.items():
        p=pkg/key;p.parent.mkdir(parents=True,exist_ok=True)
        if not p.is_file() or p.read_bytes()!=v:p.write_bytes(v)
    assert set(manifest(pkg))==set(tree)
def main():
    arg=argparse.ArgumentParser();arg.add_argument('--blood',type=P.Path,required=True);arg.add_argument('--fixtures',type=P.Path,required=True);arg.add_argument('--evidence',type=P.Path,required=True);a=arg.parse_args()
    e=a.evidence;assert e.is_dir() and not (e/'summary.json').exists()
    assert digest(a.blood)==PIN and digest(a.fixtures/'saturating-add-u32.csv')==ORACLE
    rows=list(csv.DictReader((a.fixtures/'saturating-add-u32.csv').open()))
    assert len(rows)==177 and all(int(r['expected'])==min(int(r['a'])+int(r['b']),MAX) for r in rows)
    base=read_tree(a.fixtures/'sources/baseline');equiv=read_tree(a.fixtures/'sources/equivalent_body');broken=read_tree(a.fixtures/'sources/signature_break')
    source=base['main.blood'].decode()
    observed=re.findall(r'if sample.stage11.calc\((\d+)u32,(\d+)u32\) != (\d+)u32 \{ return (\d+)u8 \}',source)
    assert len(observed)==177
    assert all(tuple(map(int,t))==(int(r['a']),int(r['b']),int(r['expected']),i+1) for i,(r,t) in enumerate(zip(rows,observed)))
    checks=[];g=None;error=None
    def check(name,condition,detail):
        checks.append({'case':name,'pass':bool(condition),'detail':detail})
        if not condition:raise AssertionError(name)
    try:
      with T.TemporaryDirectory(prefix='unravel-blood-receipts-r03-') as td:
        top=P.Path(td);pkg=top/'pkg';pkg.mkdir();root=top/'gate';root.mkdir()
        env=os.environ.copy()
        for n in ('home','cache','config','data','tmp'):(top/n).mkdir()
        toolhome=a.blood.parent
        env.update(HOME=str(top/'home'),XDG_CACHE_HOME=str(top/'cache'),XDG_CONFIG_HOME=str(top/'config'),XDG_DATA_HOME=str(top/'data'),TMPDIR=str(top/'tmp'),PATH=str(toolhome/'localclang/usr/lib/llvm-21/bin')+':'+env.get('PATH',''),LD_LIBRARY_PATH=str(toolhome/'localclang/usr/lib/x86_64-linux-gnu'))
        ver=S.run([str(a.blood),'--version'],env=env,capture_output=True,check=True,timeout=10,text=True).stdout.strip()
        assert ver=='blood 0.0.25 (store vintage #e480e909)',ver
        g=Gate(root,a.blood,ver,env,e);write_tree(pkg,base)
        def refuse(name,why,flags=FLAGS,proof=LABEL):
            before=len(g.runs)
            try:g.run(pkg,flags,proof);actual='UNEXPECTED_RUN'
            except Denied as ex:actual=str(ex)
            check(name,actual==why and len(g.runs)==before,{'observed':actual,'expected':why,'runtime_processes_before':before,'runtime_processes_after':len(g.runs)})
        good=g.build(pkg)
        check('fresh-build-accepted',good.get('state')=='ACCEPTED' and good.get('build_exit')==0,good)
        accepted=good.copy();receipt_bytes=g.current.read_bytes();artifact=root/good['artifact'];artifact_bytes=artifact.read_bytes()
        (e/'accepted-receipt.json').write_bytes(receipt_bytes)
        # Retain only public-safe self-generated baseline binary and SHA; it is not an active target.
        (e/'validated-baseline.elf').write_bytes(artifact_bytes)
        first=g.run(pkg)
        check('fresh-runtime-all-177',first['exit']==0 and first['artifact_sha256']==good['artifact_sha256'],first)
        n_jobs=len(g.jobs);before=g.current.read_bytes()
        record,app=g.authorize(pkg)
        reused=g.run(pkg)
        check('exact-noop-reuse-unproved',record['request']['proof_state']==LABEL and reused['exit']==0 and record['attempt']==good['attempt'] and len(g.jobs)==n_jobs and before==g.current.read_bytes(),{'attempt':record['attempt'],'request_id':record['request_id'],'proof_state':record['request']['proof_state'],'build_count':len(g.jobs),'runtime_exit':reused['exit']})
        write_tree(pkg,equiv);refuse('changed-source-rejects-reuse','STALE_REQUEST_FINGERPRINT')
        write_tree(pkg,base);refuse('changed-flags-rejects-reuse','FLAGS_NOT_AUTHORIZED',flags=['build','--opt','3'])
        refuse('unknown-request-proof-refused','UNSUPPORTED_OR_UNKNOWN_PROOF',proof='UNKNOWN')
        refuse('claimed-proved-request-refused','UNSUPPORTED_OR_UNKNOWN_PROOF',proof='PROVED')
        bad_receipt=json.loads(receipt_bytes);bad_receipt['request']['proof_state']='UNKNOWN';g.write(bad_receipt)
        refuse('unknown-receipt-proof-refused','RECEIPT_PROOF_UNKNOWN_OR_WRONG')
        g.write(accepted)
        # Mutate exactly one byte, keep length unchanged; digest gate must deny.
        changed=bytearray(artifact_bytes);changed[-1]^=1;artifact.write_bytes(changed)
        refuse('tampered-artifact-refused','ARTIFACT_DIGEST_MISMATCH')
        artifact.write_bytes(artifact_bytes)
        assert digest(artifact)==good['artifact_sha256']
        write_tree(pkg,broken)
        bad=g.build(pkg)
        diag=g.jobs[-1]['stdout']+'\n'+g.jobs[-1]['stderr']
        check('current-signature-build-rejected',bad['state']=='REJECTED' and bad['build_exit']==1 and bad['reason']=='BUILD_REJECTED' and not bad['stage_artifact_exists'] and 'argument_arity_mismatch' in diag and 'expected 3 arguments, got 2' in diag,{'receipt':bad,'diagnostic':diag})
        (e/'rejected-receipt.json').write_bytes(g.current.read_bytes())
        check('unique-staging-attempts',len(g.jobs)==2 and g.jobs[0]['stage_output']!=g.jobs[1]['stage_output'] and g.jobs[0]['attempt']!=g.jobs[1]['attempt'],{'attempts':[j['attempt'] for j in g.jobs]})
        check('prior-binary-retained-but-revoked',artifact.exists() and digest(artifact)==good['artifact_sha256'] and json.loads(g.current.read_bytes())['state']=='REJECTED',{'prior_artifact_sha256':digest(artifact),'latest_state':json.loads(g.current.read_bytes())['state']})
        refuse('failed-build-current-source-not-runnable','NO_CURRENT_ACCEPTED_BUILD')
        write_tree(pkg,base);refuse('failed-build-even-revert-cannot-run-old','NO_CURRENT_ACCEPTED_BUILD')
        # Build receipt is fail-closed, no stale runtime was launched by any negative control.
        check('only-two-authorized-runtimes',len(g.runs)==2 and all(x['exit']==0 and x['attempt']==good['attempt'] for x in g.runs),{'runtime_count':len(g.runs),'attempts':[x['attempt'] for x in g.runs]})
    except Exception as ex:
      error=f'{type(ex).__name__}: {ex}'
    finally:
      summary={'experiment':'round03 fail-closed receipt wrapper','scope':'single trusted local process, explicit UNPROVED only; not formal proof or malicious same-UID security','blood_sha256':PIN,'oracle_sha256':ORACLE,'oracle_rows':len(rows),'passed':sum(x['pass'] for x in checks),'total':len(checks),'actual_builds':len(g.jobs) if g else 0,'actual_runtimes':len(g.runs) if g else 0,'checks':checks,'builds':g.jobs if g else [],'runtimes':g.runs if g else [],'error':error}
      atomic_json(e/'summary.json',summary);print(json.dumps({'passed':summary['passed'],'total':summary['total'],'actual_builds':summary['actual_builds'],'actual_runtimes':summary['actual_runtimes'],'error':error,'cases':[{'case':c['case'],'pass':c['pass']} for c in checks]},indent=2))
    raise SystemExit(1 if error else 0)
if __name__=='__main__':main()
