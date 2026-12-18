"""Generate a disposable signed test envelope; never a production key."""
import base64, hashlib, json, pathlib, re, shutil, subprocess, sys, tempfile, time
def run(*args): return subprocess.check_output(args)
def enc(b): return base64.b64encode(b).decode()
def main():
    apk, apksigner, out = pathlib.Path(sys.argv[1]), sys.argv[2], pathlib.Path(sys.argv[3])
    out.mkdir(parents=True, exist_ok=True)
    info=run(apksigner,"verify","--print-certs",str(apk)).decode()
    cert=re.search(r"Signer #1 certificate SHA-256 digest: ([0-9a-fA-F]{64})",info)
    if not cert: raise ValueError("No signer")
    data=apk.read_bytes()
    payload=json.dumps({"schema":"static.capability.release/v1","id":"static.probe","label":"Static Probe","sequence":1,"expires":int(time.time())+7*86400,"habitat":"android","artifact":{"sha256":hashlib.sha256(data).hexdigest(),"bytes":len(data),"mediaType":"application/vnd.android.package-archive","providers":sys.argv[4:]},"adapter":{"packageName":"org.abundent.staticprobe.living","versionCode":1,"certificateSha256":cert.group(1).lower()},"offers":["android.launch/v1"]},separators=(",",":")).encode()
    with tempfile.TemporaryDirectory() as td:
        key=str(pathlib.Path(td)/"test.pem")
        run("openssl","ecparam","-name","prime256v1","-genkey","-noout","-out",key)
        pub=run("openssl","pkey","-in",key,"-pubout","-outform","DER")
        sig=subprocess.check_output(["openssl","dgst","-sha256","-sign",key],input=payload)
        env={"schema":"static.capability.envelope/v1","publicKey":enc(pub),"payload":enc(payload),"signature":enc(sig)}
        (out/"envelope.json").write_text(json.dumps(env))
        (out/"fingerprint.txt").write_text(hashlib.sha256(pub).hexdigest()+"\n")
        # Verify independent tool round trip and reject one altered byte.
        p=pathlib.Path(td); (p/"pub.pem").write_bytes(run("openssl","pkey","-in",key,"-pubout")); (p/"sig").write_bytes(sig)
        cmd=["openssl","dgst","-sha256","-verify",str(p/"pub.pem"),"-signature",str(p/"sig")]
        subprocess.run(cmd,input=payload,check=True)
        if subprocess.run(cmd,input=payload+b" ",capture_output=True).returncode==0: raise RuntimeError("Tamper accepted")
    shutil.copyfile(apk,out/"probe.apk")
    print("Disposable probe envelope created and OpenSSL signature/tamper check passed.")
if __name__=="__main__": main()
