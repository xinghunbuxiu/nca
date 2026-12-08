#!/usr/bin/env python3
"""Create and verify an independently signed SEG-11 P1 witness receipt.

Requires OpenSSL CLI and a witness-controlled RSA PEM key pair. The private key
must remain on the witness machine; only the public key is distributed to verifiers.
"""
import argparse, hashlib, json, os, re, stat, subprocess, tempfile
from datetime import datetime, timezone
from pathlib import Path
from zipfile import ZipFile
from pathlib import PurePosixPath

SCHEMA="NCA-SEG11-P1-WITNESS-RECEIPT-01"
VERIFIER_ID="NCA-SEG11-P1-INDEPENDENT-WITNESS-VERIFIER-01"
def verifier_source_sha256(): return sha(Path(__file__).read_bytes())
ID=re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,95}$")
def sha(data): return hashlib.sha256(data).hexdigest()
def _fsync_file(path: Path) -> None:
    fd=os.open(path,os.O_RDONLY)
    try: os.fsync(fd)
    finally: os.close(fd)
def _fsync_directory(path: Path) -> None:
    fd=os.open(path,os.O_RDONLY|getattr(os,"O_DIRECTORY",0))
    try: os.fsync(fd)
    finally: os.close(fd)
def canonical(value): return json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode("utf-8")
def openssl(*args):
    try:
        return subprocess.run(["openssl",*args],check=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    except FileNotFoundError as exc:
        raise RuntimeError("OpenSSL CLI is required") from exc
    except subprocess.CalledProcessError as exc:
        raise ValueError("OpenSSL operation failed: "+exc.stderr.decode("utf-8","replace").strip()) from exc

def public_key_fingerprint(public_key: Path) -> str:
    with tempfile.TemporaryDirectory() as td:
        der=Path(td)/"public.der"
        openssl("pkey","-pubin","-in",str(public_key),"-outform","DER","-out",str(der))
        return sha(der.read_bytes())

def rsa_signature_length(public_key: Path) -> int:
    result=openssl("rsa","-pubin","-in",str(public_key),"-modulus","-noout")
    match=re.fullmatch(r"Modulus=([0-9A-Fa-f]+)\s*",result.stdout.decode("ascii","strict"))
    if not match:
        raise ValueError("witness public key must be an RSA key")
    modulus=match.group(1)
    if len(modulus)%2:
        modulus="0"+modulus
    return len(modulus)//2

def safe_archive_path(name: str) -> bool:
    path=PurePosixPath(name)
    return bool(name) and not path.is_absolute() and chr(92) not in name and all(part not in ("",".","..") for part in path.parts)

def verify_witness_archive(archive: Path) -> dict:
    """Independent witness-side parser; deliberately does not call the Intake exporter verifier."""
    if archive.is_symlink() or not archive.is_file():
        raise ValueError("audit archive must be a regular non-symlink file")
    with ZipFile(archive,"r") as bundle:
        infos=bundle.infolist()
        names=[info.filename for info in infos]
        if len(names)!=len(set(names)):
            raise ValueError("duplicate archive entry names")
        for info in infos:
            mode=info.external_attr>>16
            if not safe_archive_path(info.filename) or info.is_dir() or (mode and stat.S_IFMT(mode) not in (0,stat.S_IFREG)):
                raise ValueError("unsafe archive entry path/type")
            if info.flag_bits & 1:
                raise ValueError("encrypted archive entries are not accepted")
        if "audit-inventory.json" not in names:
            raise ValueError("audit inventory missing")
        contents={name:bundle.read(name) for name in names}
    inventory=json.loads(contents.pop("audit-inventory.json").decode("utf-8","strict"))
    if inventory.get("schema")!="NCA-SEG11-P1-AUDIT-INVENTORY-01" or not isinstance(inventory.get("entries"),list):
        raise ValueError("unsupported audit inventory")
    indexed={}
    for item in inventory["entries"]:
        name=item.get("path") if isinstance(item,dict) else None
        if not isinstance(name,str) or not safe_archive_path(name) or name in indexed:
            raise ValueError("unsafe or duplicate inventory path")
        indexed[name]=item
    if set(contents)!=set(indexed):
        raise ValueError("archive contents do not match inventory")
    for name,raw in contents.items():
        item=indexed[name]
        if item.get("byte_length")!=len(raw) or item.get("sha256")!=sha(raw):
            raise ValueError("independent inventory digest mismatch: "+name)
    manifest_raw=contents.get("frozen-manifest.json")
    event_raw=contents.get("events.jsonl")
    if manifest_raw is None or event_raw is None:
        raise ValueError("frozen manifest or event ledger missing")
    manifest=json.loads(manifest_raw.decode("utf-8","strict"))
    core={key:value for key,value in manifest.items() if key!="manifest_sha256"}
    if manifest.get("schema")!="NCA-SEG11-P1-FROZEN-MANIFEST-01" or manifest.get("manifest_sha256")!=sha(canonical(core)):
        raise ValueError("independent frozen manifest digest/schema mismatch")
    events=[]; previous="0"*64
    for sequence,line in enumerate(event_raw.splitlines(),1):
        event=json.loads(line.decode("utf-8","strict"))
        event_core={key:value for key,value in event.items() if key!="event_sha256"}
        if event.get("sequence")!=sequence or event.get("previous_event_sha256")!=previous or event.get("event_sha256")!=sha(canonical(event_core)):
            raise ValueError("independent event chain verification failed")
        previous=event["event_sha256"]; events.append(event)
    if [event.get("event_type") for event in events]!=["RUN_OPENED","RUN_FROZEN"]:
        raise ValueError("witness requires exactly RUN_OPENED -> RUN_FROZEN")
    opened_payload=events[0].get("payload",{})
    frozen_payload=events[1].get("payload",{})
    run_id=manifest.get("run_id"); package_digest=manifest.get("package_sha256")
    if inventory.get("run_id")!=run_id or opened_payload!={"run_id":run_id,"package_sha256":package_digest}:
        raise ValueError("independent run/package binding mismatch")
    if frozen_payload.get("manifest_sha256")!=manifest.get("manifest_sha256") or frozen_payload.get("manifest_file_sha256")!=sha(manifest_raw) or frozen_payload.get("submission_count")!=manifest.get("submission_count"):
        raise ValueError("independent freeze-event binding mismatch")
    submissions=manifest.get("submissions")
    if not isinstance(submissions,list) or len(submissions)!=manifest.get("submission_count") or manifest.get("intake_close_event_sequence")!=2:
        raise ValueError("independent manifest submission count/sequence mismatch")
    expected_paths={"frozen-manifest.json","events.jsonl"}; seen=set()
    for item in submissions:
        sid=item.get("submission_id") if isinstance(item,dict) else None
        if not isinstance(sid,str) or not ID.fullmatch(sid) or sid in seen:
            raise ValueError("unsafe or duplicate frozen submission ID")
        seen.add(sid)
        raw_path=f"intake/{sid}/submission.json"; receipt_path=f"intake/{sid}/receipt.json"
        expected_paths.update((raw_path,receipt_path))
        raw=contents.get(raw_path); receipt_raw=contents.get(receipt_path)
        if raw is None or receipt_raw is None:
            raise ValueError("frozen submission or receipt missing")
        if sha(raw)!=item.get("raw_submission_sha256") or len(raw)!=item.get("byte_length") or sha(receipt_raw)!=item.get("receipt_sha256"):
            raise ValueError("independent frozen intake digest/length mismatch")
        submission=json.loads(raw.decode("utf-8","strict"))
        receipt=json.loads(receipt_raw.decode("utf-8","strict"))
        if set(submission)!={"schema_version","submission_id","task_package_sha256","responses"} or submission.get("schema_version")!="NCA-SEG11-P1-SUBMISSION-02" or submission.get("submission_id")!=sid or submission.get("task_package_sha256")!=package_digest or not isinstance(submission.get("responses"),list):
            raise ValueError("independent candidate submission envelope mismatch")
        if receipt.get("receipt_schema")!="NCA-SEG11-P1-INTAKE-RECEIPT-01" or receipt.get("submission_id")!=sid or receipt.get("task_package_sha256")!=package_digest or receipt.get("raw_submission_sha256")!=sha(raw) or receipt.get("byte_length")!=len(raw) or receipt.get("evaluation_status")!="NOT_EVALUATED":
            raise ValueError("independent intake receipt binding mismatch")
    if set(contents)!=expected_paths:
        raise ValueError("unexpected or unmanifested archive files")
    return {"ok":True,"run_id":run_id,"submission_count":manifest["submission_count"],"entry_count":len(contents),
            "archive_sha256":sha(archive.read_bytes()),"event_chain_head":events[-1]["event_sha256"],
            "manifest_sha256":manifest["manifest_sha256"]}

def create_receipt(archive: Path, witness_identity: str, custody_reference: str,
                   private_key: Path, receipt_path: Path, signature_path: Path) -> dict:
    if not isinstance(witness_identity,str) or not witness_identity.strip() or not isinstance(custody_reference,str) or not custody_reference.strip():
        raise ValueError("witness identity and external custody reference are required")
    if private_key.is_symlink() or not private_key.is_file():
        raise ValueError("witness private key must be a regular non-symlink file")
    if stat.S_IMODE(private_key.stat().st_mode) & 0o077:
        raise ValueError("witness private key permissions must deny group and other access")
    if receipt_path.resolve(strict=False)==signature_path.resolve(strict=False):
        raise ValueError("receipt and signature must use distinct output paths")
    checked=verify_witness_archive(archive)
    with ZipFile(archive,"r") as z:
        manifest=json.loads(z.read("frozen-manifest.json").decode("utf-8","strict"))
    with tempfile.TemporaryDirectory() as td:
        pub=Path(td)/"witness-public.pem"
        openssl("pkey","-in",str(private_key),"-pubout","-out",str(pub))
        fingerprint=public_key_fingerprint(pub)
        receipt={
            "schema":SCHEMA,
            "run_id":checked["run_id"],
            "archive_sha256":checked["archive_sha256"],
            "archive_byte_length":archive.stat().st_size,
            "manifest_sha256":manifest["manifest_sha256"],
            "event_chain_head":checked["event_chain_head"],
            "witness_identity":witness_identity.strip(),
            "witness_public_key_sha256":fingerprint,
            "witness_verifier_id":VERIFIER_ID,
            "witness_verifier_source_sha256":verifier_source_sha256(),
            "witnessed_at_utc_host_reported":datetime.now(timezone.utc).isoformat(),
            "timestamp_trust":"WITNESS_HOST_REPORTED_NOT_INDEPENDENTLY_TIMESTAMPED",
            "custody_reference":custody_reference.strip(),
            "verification":"ARCHIVE_VERIFIED_BEFORE_RECEIPT_SIGNING",
        }
        raw=canonical(receipt)+b"\n"
        raw_path=Path(td)/"receipt.json"; sig_path=Path(td)/"receipt.sig"
        raw_path.write_bytes(raw)
        openssl("dgst","-sha256","-sign",str(private_key),"-out",str(sig_path),str(raw_path))
        receipt_parent_existed=receipt_path.parent.exists()
        signature_parent_existed=signature_path.parent.exists()
        receipt_path.parent.mkdir(parents=True,exist_ok=True)
        signature_path.parent.mkdir(parents=True,exist_ok=True)
        if not receipt_parent_existed: _fsync_directory(receipt_path.parent.parent)
        if not signature_parent_existed and signature_path.parent!=receipt_path.parent:
            _fsync_directory(signature_path.parent.parent)
        # Exclusive creation prevents symlink following and accidental overwrite.
        # If a later durability step fails, preserve all created artifacts for review.
        with receipt_path.open("xb") as handle:
            handle.write(raw); handle.flush(); _fsync_file(receipt_path)
        _fsync_directory(receipt_path.parent)
        with signature_path.open("xb") as handle:
            handle.write(sig_path.read_bytes()); handle.flush(); _fsync_file(signature_path)
        _fsync_directory(signature_path.parent)
    return {"receipt":str(receipt_path),"signature":str(signature_path),"run_id":receipt["run_id"],
            "archive_sha256":receipt["archive_sha256"],"witness_public_key_sha256":fingerprint}

def require_independently_pinned_fingerprint(verified: dict, expected_sha256: str | None) -> str:
    """Bind a valid signature to a fingerprint obtained through an independent trusted channel."""
    if not isinstance(expected_sha256, str) or not re.fullmatch(r"[0-9a-f]{64}", expected_sha256):
        raise ValueError("an independently pinned lowercase SHA-256 witness public-key fingerprint is required")
    if verified.get("witness_public_key_sha256") != expected_sha256:
        raise ValueError("witness public-key fingerprint does not match the independently pinned trust anchor")
    return expected_sha256


def verify_receipt(archive: Path, receipt_path: Path, signature_path: Path, public_key: Path) -> dict:
    if public_key.is_symlink() or not public_key.is_file() or receipt_path.is_symlink() or signature_path.is_symlink():
        raise ValueError("public key, receipt, and signature must be regular non-symlink files")
    checked=verify_witness_archive(archive)
    raw=receipt_path.read_bytes()
    receipt=json.loads(raw.decode("utf-8","strict"))
    if not isinstance(receipt,dict) or receipt.get("schema")!=SCHEMA:
        raise ValueError("unsupported witness receipt schema")
    expected=canonical(receipt)+b"\n"
    if raw!=expected:
        raise ValueError("witness receipt is not in canonical encoding")
    if not isinstance(receipt.get("witness_identity"),str) or not receipt["witness_identity"].strip() or not isinstance(receipt.get("custody_reference"),str) or not receipt["custody_reference"].strip():
        raise ValueError("witness identity or custody reference is empty")
    recorded_verifier_digest=receipt.get("witness_verifier_source_sha256")
    if receipt.get("witness_verifier_id")!=VERIFIER_ID or not isinstance(recorded_verifier_digest,str) or not re.fullmatch(r"[0-9a-f]{64}",recorded_verifier_digest):
        raise ValueError("witness verifier source/version metadata invalid")
    if receipt.get("timestamp_trust")!="WITNESS_HOST_REPORTED_NOT_INDEPENDENTLY_TIMESTAMPED":
        raise ValueError("unexpected witness timestamp trust claim")
    fingerprint=public_key_fingerprint(public_key)
    expected_signature_length=rsa_signature_length(public_key)
    if signature_path.stat().st_size!=expected_signature_length:
        raise ValueError("witness signature length does not match RSA public-key modulus")
    if receipt.get("witness_public_key_sha256")!=fingerprint:
        raise ValueError("witness public-key fingerprint mismatch")
    with tempfile.TemporaryDirectory() as td:
        raw_path=Path(td)/"receipt.json"; raw_path.write_bytes(raw)
        try:
            subprocess.run(["openssl","dgst","-sha256","-verify",str(public_key),"-signature",str(signature_path),str(raw_path)],
                           check=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
        except subprocess.CalledProcessError as exc:
            raise ValueError("witness signature verification failed") from exc
    with ZipFile(archive,"r") as z:
        manifest=json.loads(z.read("frozen-manifest.json").decode("utf-8","strict"))
    bindings={
        "run_id":checked["run_id"],
        "archive_sha256":checked["archive_sha256"],
        "archive_byte_length":archive.stat().st_size,
        "manifest_sha256":manifest["manifest_sha256"],
        "event_chain_head":checked["event_chain_head"],
    }
    for key,value in bindings.items():
        if receipt.get(key)!=value:
            raise ValueError("witness receipt/archive binding mismatch: "+key)
    if receipt.get("verification")!="ARCHIVE_VERIFIED_BEFORE_RECEIPT_SIGNING":
        raise ValueError("witness receipt verification assertion missing")
    return {"ok":True,"run_id":checked["run_id"],"witness_identity":receipt["witness_identity"],
            "witness_verifier_id":receipt["witness_verifier_id"],
            "witness_public_key_sha256":fingerprint,"witness_verifier_source_sha256":recorded_verifier_digest,"current_verifier_source_sha256":verifier_source_sha256(),"verifier_source_matches":recorded_verifier_digest==verifier_source_sha256(),"archive_sha256":checked["archive_sha256"],
            "custody_reference":receipt["custody_reference"],
            "timestamp_trust":receipt["timestamp_trust"]}

def main():
    p=argparse.ArgumentParser(); sub=p.add_subparsers(dest="cmd",required=True)
    c=sub.add_parser("create"); c.add_argument("--archive",required=True,type=Path); c.add_argument("--witness-identity",required=True)
    c.add_argument("--custody-reference",required=True); c.add_argument("--private-key",required=True,type=Path)
    c.add_argument("--receipt",required=True,type=Path); c.add_argument("--signature",required=True,type=Path)
    v=sub.add_parser("verify"); v.add_argument("--archive",required=True,type=Path); v.add_argument("--receipt",required=True,type=Path)
    v.add_argument("--signature",required=True,type=Path); v.add_argument("--public-key",required=True,type=Path)
    a=p.parse_args()
    result=create_receipt(a.archive,a.witness_identity,a.custody_reference,a.private_key,a.receipt,a.signature) if a.cmd=="create" else verify_receipt(a.archive,a.receipt,a.signature,a.public_key)
    print(json.dumps(result,ensure_ascii=False,sort_keys=True))
if __name__=="__main__": main()
