"""TEST GET-only bounded transport for GitHub metadata and immutable archives."""
import json
import os
import re
import subprocess
import sys
import time

SEGMENT = 65536
LIMIT = 300
MAX_PARTS = 128
ZIP = re.compile(r"actions/artifacts/([1-9][0-9]*)/zip")


class ReadFailure(RuntimeError):
    pass


def check(ok,reason):
    if not ok:
        raise ReadFailure("TEST GET refused: "+reason)


def classify(error):
    text = error.lower()
    phase = "undetermined"
    if b'https://api.github.com/' in text:
        phase = "api"
    elif b'.blob.core.windows.net/' in text:
        phase = "redirect-blob"
    elif b'get "https://' in text:
        phase = "redirect"
    if any(word in text for word in (b"forbidden",b"unauthorized",b"permission denied",b"rate limit",
                                     b"certificate",b"access denied",b"authentication",b"x509")):
        return phase,"access-or-trust",False
    status = re.search(rb'\bhttp(?:/[0-9.]+)?\s+([0-9]{3})\b', text)
    if status:
        code=int(status[1])
        return phase, "HTTP-"+str(code), code in (408,502,503,504)
    if re.search(rb'\beof\s*$',text):
        return phase,"EOF",True
    if any(word in text for word in (b"connection reset by peer",b"connection timed out",b"i/o timeout",
                                    b"tls handshake timeout",b"temporary failure in name resolution")):
        return phase,"transient-connection",True
    return phase,"unclassified",False


def failed_response(stdout,stderr,timeout,span,total,tags):
    phase,reason,retry=classify(stderr)
    status=re.match(rb"HTTP/[0-9.]+ ([0-9]{3})(?: |\r|\n)",stdout)
    if status:
        code=int(status[1])
        if span and code==206:
            if re.search(rb"\r?\n\r?\n",stdout):
                _,tag,_=split_response(stdout,*span,total,partial=True)
                bind_tag(tags,tag)
            elif b"\n" in stdout:
                # A truncated header can already prove the response is wrong.
                # Only LF-terminated lines are complete. Never use any body bytes here.
                check(len(stdout)<65536,"oversized incomplete header")
                lines=[x.removesuffix(b"\r") for x in stdout.split(b"\n")[:-1]]
                tag=validate_header(lines,*span,total,complete=False)
                if tag is not None:bind_tag(tags,tag)
        if code not in (408,502,503,504) and code!=(206 if span else 200):
            return phase,"HTTP-"+str(code),False
    if reason in ("access-or-trust",) or (reason.startswith("HTTP-") and not retry):
        return phase,reason,False
    if timeout:return phase,"timeout",True
    return phase,reason,retry


def log(**fields):
    # No URL, header, response payload, exception detail or credential data.
    print(json.dumps({"TEST_read":fields},sort_keys=True),file=sys.stderr,flush=True)


def bind_tag(tags,value):
    if not tags:tags.append(value)
    check(tags[0]==value,"entity tag changed")


def request(path,deadline,span=None,total=None,tags=None):
    match=ZIP.fullmatch(path)
    name="zip-"+match[1] if match else "metadata"
    cmd=["gh","api","--hostname","github.com","--method","GET"]
    if span is not None:
        check(match,"range scope")
        cmd+=["--include","-H",f"Range: bytes={span[0]}-{span[1]}","-H","Accept-Encoding: identity"]
    cmd.append("repos/lexobe/nesp/"+path)
    env=dict(os.environ)
    for key in ("GH_DEBUG","DEBUG","GIT_TRACE","GODEBUG"):
        env.pop(key,None)
    for attempt,delay in enumerate((0,2,6),1):
        if deadline-time.monotonic()<=delay: break
        if delay:time.sleep(delay)
        at=time.monotonic()
        timeout=min((55 if span else 120) if match else 35,deadline-at)
        if timeout<=0:break
        try:
            # gh handles redirects. Never replay a redirect URL or construct a storage authorization header.
            proc=subprocess.run(cmd,capture_output=True,env=env,timeout=timeout,check=False)
        except subprocess.TimeoutExpired as exc:
            size=len(exc.stdout or b"")
            phase,reason,retry=failed_response(exc.stdout or b"",exc.stderr or b"",True,span,total,tags)
        else:
            size=len(proc.stdout)
            if proc.returncode==0:
                check(time.monotonic()<=deadline,"deadline")
                if match:
                    log(item=name,attempt=attempt,span=span,result="received",seconds=round(time.monotonic()-at,3))
                return proc.stdout
            phase,reason,retry=failed_response(proc.stdout,proc.stderr,False,span,total,tags)
            del proc
        log(item=name,attempt=attempt,span=span,phase=phase,result=reason,discarded=size,
            seconds=round(time.monotonic()-at,3),retryable=retry)
        if not retry:raise ReadFailure("TEST GET refused: "+reason)
    raise ReadFailure("TEST bounded GET exhausted: "+name)


def fetch(path,binary=False):
    check(bool(ZIP.fullmatch(path))==binary and path.startswith(("actions/","git/","pulls/"))
          and ".." not in path and "://" not in path,"read scope")
    return request(path,time.monotonic()+(LIMIT if binary else 95))


def split_response(raw,start,end,total,partial=False):
    sep=re.search(rb"\r?\n\r?\n",raw)
    check(sep and sep.start()<65536,"invalid range response")
    head,body=raw[:sep.start()].splitlines(),raw[sep.end():]
    tag=validate_header(head,start,end,total,complete=True)
    check(len(body)<=end-start+1 and (partial or len(body)==end-start+1),"segment length")
    return body,tag,head[0].split()[0].decode()


def validate_header(head,start,end,total,complete):
    check(head and re.fullmatch(rb"HTTP/[0-9.]+ 206(?: .*)?",head[0]),"range requires HTTP 206")
    fields={}
    for line in head[1:]:
        k,colon,v=line.partition(b":")
        check(colon and k and not k.startswith((b" ",b"\t")),"header structure")
        k=k.lower()
        if k in (b"content-range",b"content-length",b"etag",b"content-encoding"):
            check(k not in fields,"duplicate response header")
            fields[k]=v.strip()
    if complete or b"content-range" in fields:
        check(fields.get(b"content-range")==f"bytes {start}-{end}/{total}".encode(),"content range")
    if complete or b"content-length" in fields:
        check(fields.get(b"content-length")==str(end-start+1).encode(),"segment length")
    check(fields.get(b"content-encoding",b"identity").lower()==b"identity","content encoding")
    tag=fields.get(b"etag")
    if tag is not None:
        check(re.fullmatch(rb'(W/)?"[^"\r\n]*"|[A-Za-z0-9_-]+',tag),"invalid entity tag")
    return tag


def ranged(ident,total):
    check(type(ident) is int and ident>0 and type(total) is int and 0<total<=SEGMENT*MAX_PARTS,"range bounds")
    path=f"actions/artifacts/{ident}/zip"
    data=bytearray()
    started=time.monotonic()
    deadline=started+LIMIT
    tags=[]
    for start in range(0,total,SEGMENT):
        end=min(total,start+SEGMENT)-1
        check(len(data)==start,"non-contiguous archive")
        # Failed attempts cannot contribute any bytes to the assembled ZIP.
        raw=request(path,deadline,(start,end),total,tags)
        piece,tag,protocol=split_response(raw,start,end,total)
        bind_tag(tags,tag)
        data.extend(piece)
        log(item=ident,protocol=protocol,status=206,first=start,last=end,bytes=len(piece),total=total,
            entityTagPresent=tag is not None)
    check(time.monotonic()<=deadline and len(data)==total,"incomplete or late archive")
    return bytes(data)
