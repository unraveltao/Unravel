import sys,pathlib as p,json,copy,time,resource
sys.path.insert(0,"/input")
import receipt_checker as c
A=p.Path("/r1");B=p.Path("/r2");O=p.Path("/output")
sha=lambda p:c.digest(p.read_bytes())
assert sha(A/"SHA256SUMS")=="fcc0dac0e9ee3c8fb742aa22ac786984008ba5a5669c20562c88d4712c41a8e7"
assert sha(B/"SHA256SUMS")=="a693652a2ce6c68bb6b3256df8b4d98aacb92d39d882456a8f81c839f28602b3"
for d in (A,B):
    for line in (d/"SHA256SUMS").read_text().splitlines():
        h,n=line.split("  ",1);assert sha(d/n)==h
art={"binary":(A/"fixture.so").read_bytes(),"decompilation":(A/"sat_add32.stdout").read_bytes(),"smt2":(A/"solver-output/machine-recovered.smt2").read_bytes(),"proof":(A/"solver-output/machine-recovered.proof.gz").read_bytes(),"zword_version":(A/"zword-version.stdout").read_bytes()}
digest=c.digest
assert digest(art["binary"])=="3d7371a18190aeb0e2d9f5e5368117ff2cc61194c14d3732f253018619debb9c"
assert digest(art["smt2"])=="fde33c0f9519a923c6fa7351a411cb2d4f829f61aa091cdba1110626038f3313"
assert digest(art["proof"])=="e592c896977bc5dbe518bc5498cc8b7ce01c368c70abea84957623846ff8c9e1"
f=c.span(art["binary"],4096,13)
assert f.hex()=="89f801f0baffffffff0f42c2c3" and digest(f)=="a090e15739d60304f71d66b7d724ec736d31c6e4c9ad97c23be7323aa5779cbc"
claim={"id":"track-c-r1-machine-recovered","domain":"all pairs unsigned32 x unsigned32; SysV EDI/ESI","observable":"zero-extended RAX return value only","statement":"hand-modeled exact MOV/ADD/CMOVC/RET byte whitelist vs Zword recovered saturating-add candidate; SMT disequality UNSAT reported in R1","not_claimed":["kernel proof","full x86 machine state","stack/RET proof","official decoder evaluation","hardware correctness"],"checker":"Z3 4.13.4.0 proof objects retained; proof validity not checked here"}
receipt={"schema":c.SCHEMA,"function":{"name":"sat_add32","address":4096,"size":13,"sha256":digest(f)},"claim":claim,"artifacts":{k:digest(v) for k,v in art.items()}}
policy={"receipt":receipt,"whitelist":[f.hex()]}
P=c.canon(policy);R=c.canon(receipt);anchor=digest(P)
(O/"trusted-policy.json").write_bytes(P);(O/"receipt.json").write_bytes(R);(O/"trusted-policy.sha256").write_text(anchor+"\n")
items=[]
def case(name,expected,receipt_bytes=R,blobs=art,policy_bytes=P,anchor_sha=anchor):
    t=time.monotonic();actual=c.verify(policy_bytes,anchor_sha,receipt_bytes,blobs)
    items.append({"name":name,"expected":expected,**actual,"elapsed_us":round((time.monotonic()-t)*1e6,2),"pass":actual["status"]==expected and actual["proof_validation"]=="NOT_RUN" and actual["promotion_allowed"] is False})
def update_blob(key,val,base=receipt,blobs=art,rehash=True):
    r=copy.deepcopy(base);a=dict(blobs);a[key]=val
    if rehash:r["artifacts"][key]=digest(val)
    return r,a
case("legitimate_pinned_receipt","BINDING_OK_NOT_PROOF_VALIDATION")
r=copy.deepcopy(receipt);r["artifacts"]["proof"]="0"*64
case("stale_proof_hash","REJECT_ARTIFACT_DIGEST",c.canon(r))
r,a=update_blob("proof",art["proof"][:-1]+bytes([art["proof"][-1]^1]),rehash=False)
case("changed_proof_without_rehash","REJECT_ARTIFACT_DIGEST",c.canon(r),a)
r,a=update_blob("proof",art["proof"][:-1]+bytes([art["proof"][-1]^1]))
case("changed_proof_self_rehashed","REJECT_CERTIFICATE_BINDING",c.canon(r),a)
r,a=update_blob("proof",(B/"solver-output/mutant-recovered.proof.gz").read_bytes())
case("different_real_proof_self_rehashed","REJECT_CERTIFICATE_BINDING",c.canon(r),a)
r=copy.deepcopy(receipt);r["claim"]["observable"]="all x86 state"
case("changed_theorem_claim","REJECT_CLAIM",c.canon(r))
p2={"receipt":r,"whitelist":policy["whitelist"]}
case("claim_and_policy_rewritten_old_anchor","REJECT_POLICY_DIGEST",c.canon(r),art,c.canon(p2))
flip=(B/"flip-cmov.so").read_bytes();r,a=update_blob("binary",flip,rehash=False)
case("mutated_bytes_old_receipt","REJECT_ARTIFACT_DIGEST",c.canon(r),a)
r,a=update_blob("binary",flip)
case("mutated_bytes_stale_decompiler","REJECT_DECOMPILER_IDENTITY",c.canon(r),a)
r,a=update_blob("decompilation",(B/"zword-flip.stdout").read_bytes(),r,a)
r["function"]["sha256"]=digest(c.span(flip,4096,13))
case("unsupported_opcode_fresh_identity","UNKNOWN_UNSUPPORTED_OPCODE",c.canon(r),a)
jf=json.loads(art["decompilation"]);jf["binary_id"]=jf["input"]["binary_id"]=digest(flip)
rf,af=update_blob("decompilation",c.canon(jf),r,a)
case("mutated_bytes_spoofed_old_text","UNKNOWN_UNSUPPORTED_OPCODE",c.canon(rf),af)
rf["function"]["sha256"]=receipt["function"]["sha256"]
case("forged_function_digest","REJECT_FUNCTION_DIGEST",c.canon(rf),af)
r=copy.deepcopy(receipt);r["function"]["size"]=12
case("wrong_function_extent","REJECT_BOUNDARY",c.canon(r))
r=copy.deepcopy(receipt);r["function"]["address"]=4097
case("wrong_function_address","REJECT_BOUNDARY",c.canon(r))
case("duplicate_json_key","REJECT_MALFORMED",R[:-1]+b',"schema":"duplicate"}')
bad=b"\x00"+art["binary"][1:];r,a=update_blob("binary",bad)
jf=json.loads(art["decompilation"]);jf["binary_id"]=jf["input"]["binary_id"]=digest(bad)
r,a=update_blob("decompilation",c.canon(jf),r,a)
case("malformed_elf_with_fresh_hashes","REJECT_MALFORMED",c.canon(r),a)
r,a=update_blob("smt2",art["smt2"]+b"\n(assert true)\n")
case("different_query_self_rehashed","REJECT_CERTIFICATE_BINDING",c.canon(r),a)
jf=json.loads(art["decompilation"]);jf["analysis_status"]="partial"
r,a=update_blob("decompilation",c.canon(jf))
case("partial_decompile","UNKNOWN_PARTIAL",c.canon(r),a)
r=copy.deepcopy(receipt);r["verdict"]="PASS"
case("attempted_receipt_proof_promotion","REJECT_SCHEMA",c.canon(r))
a=dict(art);del a["proof"]
case("missing_proof_artifact","REJECT_SCHEMA",R,a)
case("missing_trusted_anchor","REJECT_POLICY_DIGEST",anchor_sha="")
assert len(items)==21
report={"scope":"Pure bytes-in/structured-status-out binding checker; not proof validity, trust anchor independently fixed by verifier. R1/R2 manifests pinned and re-hashed. No solver run or binary execution this round.","trusted_policy_sha":anchor,"receipt_sha":digest(R),"artifact_hashes":receipt["artifacts"],"cases":items,"pass":sum(x["pass"] for x in items),"total":len(items),"promotion_allowed_count":sum(x["promotion_allowed"] for x in items),"max_rss_kib":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}
(O/"result.json").write_text(json.dumps(report,indent=2)+"\n")
print(json.dumps(report,indent=2))
sys.exit(0 if report["pass"]==report["total"] else 1)
