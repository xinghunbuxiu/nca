#!/usr/bin/env python3
"""Create and verify an independently signed SEG-11 P1 witness receipt.

Requires OpenSSL CLI and a witness-controlled RSA PEM key pair. The private key
must remain on the witness machine; only the public key is distributed to verifiers.
"""
import argparse, hashlib, json, os, re, subprocess, tempfile
from datetime import datetime, timezone
from pathlib import Path
from zipfile import ZipFile
from segmentation11_p1_audit_export import verify as verify_export

SCHEMA="NCA-SEG11-P1-WITNESS-RECEIPT-01"
def sha(data): return hashlib.sha256(data).hexdigest()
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
    match=re.fullmatch(r"Modulus=([0-9A-Fa-f]+)\\s*",result.stdout.decode("ascii","strict"))
    if not match:
        raise ValueError("witness public key must be an RSA key")
    modulus=match.group(1)
    if len(modulus)%2:
        modulus="0"+modulus
    return len(modulus)//2

def create_receipt(archive: Path, witness_identity: str, custody_reference: str,
                   private_key: Path, receipt_path: Path, signature_path: Path) -> dict:
    if not isinstance(witness_identity,str) or not witness_identity.strip() or not isinstance(custody_reference,str) or not custody_reference.strip():
        raise ValueError("witness identity and external custody reference are required")
    if private_key.is_symlink() or not private_key.is_file():
        raise ValueError("witness private key must be a regular non-symlink file")
    if receipt_path.resolve(strict=False)==signature_path.resolve(strict=False):
        raise ValueError("receipt and signature must use distinct output paths")
    checked=verify_export(archive)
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
            "witnessed_at_utc_host_reported":datetime.now(timezone.utc).isoformat(),
            "timestamp_trust":"WITNESS_HOST_REPORTED_NOT_INDEPENDENTLY_TIMESTAMPED",
            "custody_reference":custody_reference.strip(),
            "verification":"ARCHIVE_VERIFIED_BEFORE_RECEIPT_SIGNING",
        }
        raw=canonical(receipt)+b"\n"
        raw_path=Path(td)/"receipt.json"; sig_path=Path(td)/"receipt.sig"
        raw_path.write_bytes(raw)
        openssl("dgst","-sha256","-sign",str(private_key),"-out",str(sig_path),str(raw_path))
        receipt_path.parent.mkdir(parents=True,exist_ok=True); signature_path.parent.mkdir(parents=True,exist_ok=True)
        # Exclusive creation prevents symlink following and accidental overwrite.
        # If the second write fails, preserve the first artifact for manual review.
        with receipt_path.open("xb") as handle:
            handle.write(raw); handle.flush(); os.fsync(handle.fileno())
        with signature_path.open("xb") as handle:
            handle.write(sig_path.read_bytes()); handle.flush(); os.fsync(handle.fileno())
    return {"receipt":str(receipt_path),"signature":str(signature_path),"run_id":receipt["run_id"],
            "archive_sha256":receipt["archive_sha256"],"witness_public_key_sha256":fingerprint}

def verify_receipt(archive: Path, receipt_path: Path, signature_path: Path, public_key: Path) -> dict:
    if public_key.is_symlink() or not public_key.is_file() or receipt_path.is_symlink() or signature_path.is_symlink():
        raise ValueError("public key, receipt, and signature must be regular non-symlink files")
    checked=verify_export(archive)
    raw=receipt_path.read_bytes()
    receipt=json.loads(raw.decode("utf-8","strict"))
    if not isinstance(receipt,dict) or receipt.get("schema")!=SCHEMA:
        raise ValueError("unsupported witness receipt schema")
    expected=canonical(receipt)+b"\n"
    if raw!=expected:
        raise ValueError("witness receipt is not in canonical encoding")
    if not isinstance(receipt.get("witness_identity"),str) or not receipt["witness_identity"].strip() or not isinstance(receipt.get("custody_reference"),str) or not receipt["custody_reference"].strip():
        raise ValueError("witness identity or custody reference is empty")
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
            "witness_public_key_sha256":fingerprint,"archive_sha256":checked["archive_sha256"],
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
