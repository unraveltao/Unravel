import sys, json, struct, hashlib, pathlib as p, csv, ctypes, copy, time, gzip, resource
sys.path.insert(0,"/solver")
import z3
R=p.Path("/r1");I=p.Path("/input");O=p.Path("/output")
sha=lambda b:hashlib.sha256(b).hexdigest()
file_sha=lambda f:sha(f.read_bytes())
orig=(R/"fixture.so").read_bytes();flip=(I/"flip-cmov.so").read_bytes()
j1=json.loads((R/"sat_add32.stdout").read_bytes());j2=json.loads((I/"zword-flip.stdout").read_bytes())
vaddr=0x1000;extent=13
def function_bytes(elf,addr,size):
    # independent ELF64 little-endian x86-64 executable segment mapping, no detached raw file trust.
    assert elf[:7]==b"\x7fELF\x02\x01\x01"
    e=struct.unpack_from("<HHIQQQIHHHHHH",elf,16)
    assert e[1]==62 and e[8]==56 and e[9]<=64
    phoff=e[4];hits=[]
    for i in range(e[9]):
        t,flags,off,va,pa,filesz,memsz,align=struct.unpack_from("<IIQQQQQQ",elf,phoff+i*56)
        if t==1 and flags&1 and va<=addr and addr+size<=va+filesz:
            start=off+(addr-va);end=start+size
            assert end<=len(elf)
            hits.append((start,elf[start:end]))
    assert len(hits)==1,(addr,hits)
    return hits[0]
o1,bytes1=function_bytes(orig,vaddr,extent);o2,bytes2=function_bytes(flip,vaddr,extent)
assert bytes1.hex()=="89f801f0baffffffff0f42c2c3" and bytes2.hex()=="89f801f0baffffffff0f43c2c3"
assert bytes1==(R/"text.bin").read_bytes()[:extent] and bytes2==(I/"flip-cmov.text").read_bytes()[:extent]
def pseudocode(j):return "\n".join(x["text"] for x in j["lines"])
t1=pseudocode(j1);t2=pseudocode(j2)
assert t2==t1.replace("v1 < rdi","v1 >= rdi")
cert={"binary_sha":sha(orig),"function_address":vaddr,"size":extent,"function_sha":sha(bytes1),"pseudocode_sha":sha(t1.encode()),"proof_sha":file_sha(R/"solver-output/machine-recovered.proof.gz"),"claim":"u32-return-only machine vs recovered saturation R1"}
assert cert["proof_sha"]=="e592c896977bc5dbe518bc5498cc8b7ce01c368c70abea84957623846ff8c9e1"
(O/"r1-certificate-binding.json").write_text(json.dumps(cert,indent=2)+"\n")
def identity_guard(elf,j):
    if j.get("binary_id")!=sha(elf) or j.get("input",{}).get("binary_id")!=sha(elf) or j.get("input",{}).get("path_check")!="full_digest":
        return "REJECT_DIGEST"
    if j.get("function",{}).get("name")!="sat_add32" or int(j["function"]["address"],16)!=vaddr or j["function"]["size"]!=extent or int(j["function"]["end"],16)!=vaddr+extent:
        return "REJECT_BOUNDARY"
    if j.get("analysis_status")!="complete":return "UNKNOWN_PARTIAL"
    return "IDENTITY_OK"
def whitelist(elf,j):
    g=identity_guard(elf,j)
    if g!="IDENTITY_OK":return g
    _,b=function_bytes(elf,vaddr,extent)
    return "BYTE_WHITELIST_OK" if b==bytes1 else "UNKNOWN_UNSUPPORTED_BYTES"
def bind(elf,j,cert):
    g=identity_guard(elf,j)
    if g!="IDENTITY_OK":return g
    _,b=function_bytes(elf,vaddr,extent)
    expected=(sha(elf),vaddr,extent,sha(b),sha(pseudocode(j).encode()),file_sha(R/"solver-output/machine-recovered.proof.gz"))
    given=tuple(cert[k] for k in ("binary_sha","function_address","size","function_sha","pseudocode_sha","proof_sha"))
    return "BINDING_OK_NOT_PROOF_VALIDATION" if expected==given else "REJECT_CERTIFICATE_BINDING"
forged=copy.deepcopy(j1);forged["binary_id"]=forged["input"]["binary_id"]=sha(flip)
badbound=copy.deepcopy(j1);badbound["function"]["address"]="0x1001";badbound["function"]["end"]="0x100e"
badclaim=dict(cert);badclaim["pseudocode_sha"]="0"*64
checks=[
 ("original",whitelist(orig,j1),"BYTE_WHITELIST_OK"),
 ("original_certificate",bind(orig,j1,cert),"BINDING_OK_NOT_PROOF_VALIDATION"),
 ("stale_decomp",whitelist(flip,j1),"REJECT_DIGEST"),
 ("fresh_mutated_decomp",whitelist(flip,j2),"UNKNOWN_UNSUPPORTED_BYTES"),
 ("spoofed_digest_old_text",whitelist(flip,forged),"UNKNOWN_UNSUPPORTED_BYTES"),
 ("reuse_stale_proof_with_fresh_metadata",bind(flip,j2,cert),"REJECT_CERTIFICATE_BINDING"),
 ("reuse_stale_proof_with_spoofed_metadata",bind(flip,forged,cert),"REJECT_CERTIFICATE_BINDING"),
 ("wrong_function_boundary",whitelist(orig,badbound),"REJECT_BOUNDARY"),
 ("altered_claim",bind(orig,j1,badclaim),"REJECT_CERTIFICATE_BINDING")]
assert all(actual==expect for _,actual,expect in checks)
# Separate experimental model for exact mutated 0x43 opcode, excluded from the R1 trust whitelist.
# Manually translate pinned X86/Arith/Scalar.lean addFlags cf formula, including inverted Cond.aboveOrEqual.
z3.set_param(proof=True)
a,b=z3.BitVecs("a b",32);v=a+b
cf=z3.Extract(31,31,(a&b)|((a|b)&~v))==1
carry=z3.BoolVal(False)
bits=[]
for i in range(32):
    ai=z3.Extract(i,i,a)==1;bi=z3.Extract(i,i,b)==1
    bits.append(z3.If(z3.Xor(z3.Xor(ai,bi),carry),z3.BitVecVal(1,1),z3.BitVecVal(0,1)))
    carry=z3.Or(z3.And(ai,bi),z3.And(z3.Xor(ai,bi),carry))
maxv=z3.BitVecVal(0xffffffff,32)
correct=z3.ZeroExt(32,z3.If(cf,maxv,v));wrong=z3.ZeroExt(32,z3.If(z3.Not(cf),maxv,v))
rec=z3.ZeroExt(32,z3.If(z3.UGE(v,a),maxv,v))
wide=z3.ZeroExt(1,a)+z3.ZeroExt(1,b)
spec=z3.ZeroExt(32,z3.If(z3.UGT(wide,z3.BitVecVal(0xffffffff,33)),maxv,z3.Extract(31,0,wide)))
lib1=ctypes.CDLL(str(R/"fixture.so"));lib2=ctypes.CDLL(str(I/"flip-cmov.so"))
def fn(lib):
    f=lib.sat_add32;f.argtypes=[ctypes.c_uint32,ctypes.c_uint32];f.restype=ctypes.c_uint64;return f
f1=fn(lib1);f2=fn(lib2)
def solve(name,predicate,wanted):
    t=time.monotonic();q=z3.Solver();q.set(timeout=5000);q.add(predicate)
    (O/(name+".smt2")).write_text(q.to_smt2());x=q.check()
    row={"name":name,"solver":str(x),"expected":wanted,"seconds":time.monotonic()-t,"smt_sha":file_sha(O/(name+".smt2"))}
    if x==z3.unsat:
        raw=q.proof().sexpr().encode()
        if len(raw)<=32*1024*1024:
            proof=O/(name+".proof.gz");proof.write_bytes(gzip.compress(raw,mtime=0));assert gzip.decompress(proof.read_bytes())==raw
            row.update(proof_sha=file_sha(proof),proof_bytes=proof.stat().st_size,proof_raw_bytes=len(raw))
        else:row.update(status="UNKNOWN_PROOF_SIZE")
    elif x==z3.sat:
        mod=q.model();u=mod.eval(a,model_completion=True).as_long();w=mod.eval(b,model_completion=True).as_long()
        values={"a":u,"b":w,"correct_native":f1(u,w),"flipped_native":f2(u,w),"oracle":min(u+w,0xffffffff),"flipped_model":mod.eval(wrong,model_completion=True).as_long()}
        assert values["correct_native"]==values["oracle"] and values["flipped_native"]==values["flipped_model"] and values["correct_native"]!=values["flipped_native"]
        row["counterexample"]=values
        (O/(name+".model.txt")).write_text(mod.sexpr()+"\n")
    else:row["reason"]=q.reason_unknown()
    row["matches_expected"]=str(x)==wanted and row.get("status")!="UNKNOWN_PROOF_SIZE"
    return row
queries=[solve("source-cf-vs-ripple",cf!=carry,"unsat"),solve("mutant-recovered",wrong!=rec,"unsat"),solve("mutant-oracle",wrong!=spec,"sat")]
samples=[]
for row in csv.DictReader((I/"oracle.csv").open()):
    u,w,z=(int(row[k]) for k in ("a","b","expected"))
    assert z==min(u+w,0xffffffff)
    v1=f1(u,w);v2=f2(u,w);vm=(0xffffffff if u+w<=0xffffffff else ((u+w)&0xffffffff))
    samples.append((u,w,z,v1,v2,vm))
with (O/"native-observed.csv").open("w") as f:
    f.write("a,b,expected,original,flip,flip_model\n");f.writelines(",".join(map(str,row))+"\n" for row in samples)
report={"scope":"Identity/byte/certificate boundary tests plus independent manually translated carry formula and explicit CMOVNC control. Not official Lean/AnTT kernel evaluation. Return-value only, no stack/RET machine-state proof.","r1_sha":sha(orig),"r2_sha":sha(flip),"r1_fileoff":o1,"r2_fileoff":o2,"r1_bytes":bytes1.hex(),"r2_bytes":bytes2.hex(),"r1_function_sha":sha(bytes1),"r2_function_sha":sha(bytes2),"oracle_sha":file_sha(I/"oracle.csv"),"zword_both_complete":True,"guards":[{"test":n,"actual":a,"expected":e} for n,a,e in checks],"solver":z3.get_full_version(),"queries":queries,"native_rows":len(samples),"r1_matches":sum(x[2]==x[3] for x in samples),"r2_model_matches":sum(x[4]==x[5] for x in samples),"r2_oracle_mismatches":sum(x[2]!=x[4] for x in samples),"native_sha":file_sha(O/"native-observed.csv"),"max_rss_kib":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}
report["all_expected"]=all(q["matches_expected"] for q in queries) and report["native_rows"]==report["r1_matches"]==report["r2_model_matches"]==177 and report["r2_oracle_mismatches"]>0
(O/"result.json").write_text(json.dumps(report,indent=2)+"\n")
print(json.dumps(report,indent=2))
sys.exit(0 if report["all_expected"] else 1)