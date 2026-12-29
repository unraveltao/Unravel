"""Pure, fail-closed binding checker. No I/O, no SMT or theorem proof validation."""
import hashlib,json,struct
SCHEMA="unravel.binary-evidence-binding.v1"
KEYS=("binary","decompilation","smt2","proof","zword_version")
LIMITS={"binary":1048576,"decompilation":262144,"smt2":2097152,"proof":5242880,"zword_version":4096}
MAX_JSON=262144
def digest(b):return hashlib.sha256(b).hexdigest()
def canon(x):return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()
def load(b):
    if not isinstance(b,bytes) or len(b)>MAX_JSON:raise ValueError("JSON bound")
    def unique(pairs):
        x={}
        for k,v in pairs:
            if k in x:raise ValueError("duplicate key")
            x[k]=v
        return x
    return json.loads(b,object_pairs_hook=unique,parse_constant=lambda v:(_ for _ in ()).throw(ValueError("nonfinite")))
def hex64(v):return isinstance(v,str) and len(v)==64 and all(c in "0123456789abcdef" for c in v)
def exact(x,keys):return isinstance(x,dict) and set(x)==set(keys)
def result(s,detail):return {"status":s,"detail":detail,"proof_validation":"NOT_RUN","promotion_allowed":False}
def span(elf,addr,size):
    """ELF64 LE x86-64 ET_DYN/EXEC; only one file-backed executable PT_LOAD covers entire range."""
    if not (isinstance(addr,int) and not isinstance(addr,bool) and isinstance(size,int) and not isinstance(size,bool) and 0<size<=4096 and 0<=addr<2**64 and addr+size<=2**64):raise ValueError("extent")
    if len(elf)<64 or elf[:7]!=b"\x7fELF\x02\x01\x01":raise ValueError("ELF format")
    e=struct.unpack_from("<HHIQQQIHHHHHH",elf,16)
    if e[0] not in (2,3) or e[1]!=62 or e[2]!=1 or e[7]!=64 or e[8]!=56 or not (1<=e[9]<=64):raise ValueError("ELF identity/header")
    start=e[4]
    if start+e[8]*e[9]>len(elf):raise ValueError("program header bounds")
    hits=[]
    for i in range(e[9]):
        t,flags,off,va,pa,filesz,memsz,align=struct.unpack_from("<IIQQQQQQ",elf,start+i*56)
        if t!=1:continue
        if filesz>memsz or off+filesz>len(elf) or va+memsz>2**64:raise ValueError("load bounds")
        if flags&1 and va<=addr and addr+size<=va+filesz:
            s=off+addr-va;hits.append(elf[s:s+size])
    if len(hits)!=1:raise ValueError("ambiguous or unmapped executable range")
    return hits[0]
def verify(policy_bytes,anchor_sha,receipt_bytes,artifacts):
    # The caller must obtain anchor_sha independently of untrusted receipts and artifacts.
    if not hex64(anchor_sha) or not isinstance(policy_bytes,bytes) or digest(policy_bytes)!=anchor_sha:
        return result("REJECT_POLICY_DIGEST","independent trust anchor")
    try:
        policy=load(policy_bytes);receipt=load(receipt_bytes)
        fields=("schema","function","claim","artifacts")
        if not exact(policy,("receipt","whitelist")) or not exact(policy["receipt"],fields) or not exact(receipt,fields):
            return result("REJECT_SCHEMA","receipt or policy fields")
        expected=policy["receipt"]
        if receipt["schema"]!=SCHEMA or expected["schema"]!=SCHEMA:return result("REJECT_SCHEMA","version")
        f=receipt["function"];ef=expected["function"]
        if not exact(f,("name","address","size","sha256")) or not exact(ef,("name","address","size","sha256")):
            return result("REJECT_SCHEMA","function fields")
        if any(type(f[k]) is not type(ef[k]) or f[k]!=ef[k] for k in ("name","address","size")):
            return result("REJECT_BOUNDARY","independently fixed function identity/extent")
        if not hex64(f["sha256"]) or not isinstance(receipt["claim"],dict):
            return result("REJECT_SCHEMA","function hash or claim")
        if not exact(artifacts,KEYS) or not exact(receipt["artifacts"],KEYS) or not exact(expected["artifacts"],KEYS):
            return result("REJECT_SCHEMA","artifact set")
        for k in KEYS:
            b=artifacts[k]
            if not isinstance(b,bytes) or not 0<len(b)<=LIMITS[k] or not hex64(receipt["artifacts"][k]):
                return result("REJECT_SCHEMA","artifact type/size: "+k)
            if digest(b)!=receipt["artifacts"][k]:
                return result("REJECT_ARTIFACT_DIGEST",k)
        j=load(artifacts["decompilation"])
        actual_sha=digest(artifacts["binary"])
        if j.get("binary_id")!=actual_sha or j.get("input",{}).get("binary_id")!=actual_sha or j.get("input",{}).get("path_check")!="full_digest":
            return result("REJECT_DECOMPILER_IDENTITY","Zword top and input binary id")
        jf=j.get("function",{})
        if jf.get("name")!=f["name"] or int(jf["address"],16)!=f["address"] or type(jf["size"]) is not int or jf["size"]!=f["size"] or int(jf["end"],16)!=f["address"]+f["size"]:
            return result("REJECT_BOUNDARY","Zword extent")
        if j.get("analysis_status")!="complete":return result("UNKNOWN_PARTIAL","decompilation incomplete")
        fn=span(artifacts["binary"],f["address"],f["size"])
        if digest(fn)!=f["sha256"]:return result("REJECT_FUNCTION_DIGEST","actual ELF function bytes")
        if not isinstance(policy["whitelist"],list) or not policy["whitelist"] or not all(isinstance(x,str) and len(x)%2==0 for x in policy["whitelist"]):
            return result("REJECT_SCHEMA","trusted byte whitelist")
        if fn.hex() not in policy["whitelist"]:
            return result("UNKNOWN_UNSUPPORTED_OPCODE","exact byte span outside pinned supported subset")
        if canon(receipt["claim"])!=canon(expected["claim"]):return result("REJECT_CLAIM","claim differs from independent trusted policy")
        if canon(receipt["function"])!=canon(expected["function"]) or canon(receipt["artifacts"])!=canon(expected["artifacts"]):
            return result("REJECT_CERTIFICATE_BINDING","receipt cannot self-authorize different artifacts")
        return result("BINDING_OK_NOT_PROOF_VALIDATION","all identity and trusted binding checks agree")
    except (ValueError,KeyError,TypeError,AttributeError,IndexError,OverflowError,struct.error,UnicodeError,RecursionError):
        return result("REJECT_MALFORMED","invalid JSON, metadata or ELF")
