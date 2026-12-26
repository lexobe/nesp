"""TEST offline GET behavior and the exact boundaries of historical artifact 17903403439."""
import sys
import io
import os
from pathlib import Path
import subprocess
import unittest
import zipfile
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
import TESTGet as T
import TESTCheck as G

DATA=bytes(range(256))*2072+bytes(200)
SIZE=530632
assert len(DATA)==SIZE
URL="actions/artifacts/17903403439/zip"
PIN=G.sha(DATA)


def response(body,rc=0,error=b''):
    return subprocess.CompletedProcess([],rc,body,error)


class Reads(unittest.TestCase):
    def setUp(self):
        self.now=0
        self.calls=[]
        self.error=None
        self.log=io.StringIO()
        self.run=dict(id=51925476595,head_sha='b'*40,head_branch='TEST-binding29')
        self.asset=dict(id=17903403439,workflow_run=dict(self.run,repository_id=G.binding.RID,
            head_repository_id=G.binding.RID),expired=False,size_in_bytes=SIZE,digest="sha256:"+PIN)
        for obj,attr,val in [(T.time,"monotonic",lambda:self.now),(T.time,"sleep",self.advance),
                             (sys,"stderr",self.log),(T.subprocess,"run",self.transfer)]:
            m=patch.object(obj,attr,val)
            m.start()
            self.addCleanup(m.stop)

    def advance(self,n):
        self.now+=n

    def transfer(self,args,**kwargs):
        self.assertEqual(args[:6],["gh","api","--hostname","github.com","--method","GET"])
        self.assertEqual(args[-1],"repos/lexobe/nesp/"+URL)
        self.assertTrue(kwargs["capture_output"])
        text=next(x for x in args if x.startswith("Range: bytes="))
        start,end=map(int,text.split("=")[1].split("-"))
        self.calls.append((start,end))
        value=(f'HTTP/1.1 206 Partial Content\r\nContent-Length: {end-start+1}\r\n'
               f'Content-Range: bytes {start}-{end}/{SIZE}\r\nETag: "same"\r\n\r\n').encode()+DATA[start:end+1]
        if self.error:return self.error(value,len(self.calls))
        return response(value)

    def fetch(self):
        return G.read_zip(self.asset,self.run)

    def test_complete(self):
        self.assertEqual(self.fetch(),DATA)
        self.assertEqual(self.calls,[(65536*n,min(SIZE-1,65536*n+65535)) for n in range(9)])
        self.assertEqual(self.calls[-1],(524288,530631))

    def test_drop_only_failed_attempt(self):
        def transfer(raw,n):
            if n==2:return response(raw[:117],1,b'Get "https://hidden.blob.core.windows.net/PRIVATE": EOF')
            if n==3:raise subprocess.TimeoutExpired(['gh'],55,output=raw[:222])
            return response(raw)
        self.error=transfer
        self.assertEqual(self.fetch(),DATA)
        self.assertEqual(self.calls[1:4],[(65536,131071)]*3)
        self.assertEqual(len(self.calls),11)
        self.assertNotIn("PRIVATE",self.log.getvalue())
        self.assertNotIn("https:",self.log.getvalue())
        self.assertIn("redirect-blob",self.log.getvalue())

    def test_timeout_cap(self):
        def timeout(raw,n):
            raise subprocess.TimeoutExpired(['gh'],55,output=raw[:101])
        self.error=timeout
        with self.assertRaises(T.ReadFailure): self.fetch()
        self.assertEqual(len(self.calls),3)

    def test_global_deadline(self):
        def slow(raw,n):
            self.advance(52)
            return response(raw)
        self.error=slow
        with self.assertRaises(T.ReadFailure): self.fetch()
        self.assertEqual(len(self.calls),6)

    def test_no_permission_or_protocol_retry(self):
        def deny(raw,n):
            raise subprocess.TimeoutExpired(['gh'],55,output=b'HTTP/1.1 403 Forbidden',stderr=b'EOF')
        cases=[deny,lambda r,n:response(b'HTTP/1.1 401\r\n',1,b'EOF'),
               lambda r,n:response(b'',1,b'permission denied HTTP 503'),
               lambda r,n:response(b'',1,b'x509: certificate error'),
               lambda r,n:response(r.replace(b' 206 ',b' 200 ')),
               lambda r,n:response(r[:-1]),
               lambda r,n:response(r.replace(b'/530632',b'/530631')),
               lambda r,n:response(r.replace(b'Content-Range:',b'Content-Range: bad\r\nContent-Range:'))]
        for bad in cases:
            self.calls.clear()
            self.error=bad
            with self.assertRaises(T.ReadFailure):self.fetch()
            self.assertEqual(len(self.calls),1)

    def test_invalid_ranges(self):
        for old,new in [(b'65536-131071',b'65535-131071'),(b'65536-131071',b'65537-131071'),
                        (b'65536-131071',b'0-65535'),(b'ETag: "same"',b'ETag: "stale"'),
                        (b'Content-Length: 65536',b'Content-Length: 65535')]:
            self.calls.clear()
            self.error=lambda raw,n:response(raw.replace(old,new) if n==2 else raw)
            with self.assertRaises(T.ReadFailure):self.fetch()
            self.assertEqual(len(self.calls),2)

    def test_last(self):
        self.error=lambda raw,n:response(raw.replace(b'524288-530631',b'524288-530632') if n==9 else raw)
        with self.assertRaises(T.ReadFailure):self.fetch()
        self.assertEqual(len(self.calls),9)

    def test_conflicting_headers_on_transport_failure(self):
        for field, changed in [(b"bytes 0-",b"bytes 1-"),(b'ETag: "same"',b"Content-Encoding: gzip")]:
            self.calls.clear()
            def broken(raw,n):
                raise subprocess.TimeoutExpired(["gh"],55,output=raw.replace(field,changed)[:200])
            self.error=broken
            with self.assertRaises(T.ReadFailure):self.fetch()
            self.assertEqual(len(self.calls),1)

    def test_truncated_headers(self):
        header=b"HTTP/1.1 206 Partial Content\r\n"
        for field in (b"Content-Range: bytes 1-65535/530632", b"Content-Length: 65537",
                      b"Content-Encoding: gzip", b"ETag: \"one\"\r\nETag: \"two\""):
            self.calls.clear()
            def broken(raw,n):
                raise subprocess.TimeoutExpired(["gh"],55,output=header+field+b"\r\n")
            self.error=broken
            with self.assertRaises(T.ReadFailure):self.fetch()
            self.assertEqual(len(self.calls),1)
        self.calls.clear()
        self.error=lambda raw,n:response(header+b'ETag: "other"\n',1,b'EOF') if n==2 else response(raw)
        with self.assertRaises(T.ReadFailure):self.fetch()
        self.assertEqual(len(self.calls),2)
        self.calls.clear()
        self.error=lambda raw,n:response(header+b"Content-Range: bytes 0-65535/530632\r\nContent-L",1,b"EOF") if n==1 else response(raw)
        self.assertEqual(self.fetch(),DATA)
        self.assertEqual(self.calls[:2],[(0,65535)]*2)

    def test_visible_conflict_pairs(self):
        first=b"HTTP/1.1 206 Partial Content\r\n"
        bad_range=b"Content-Range: bytes 1-65535/530632\r\n"
        ok_range=b"Content-Range: bytes 0-65535/530632\r\n"
        ok_length=b"Content-Length: 65536\r\n"
        for close in [b"", b"\r\n"]:
            for conflict in [bad_range, bad_range+ok_length, ok_range+b"Content-Length: 65535\r\n",
                             ok_range+ok_length+b"Content-Encoding: gzip\r\n",ok_range+ok_range+ok_length,
                             ok_range+ok_length+ok_length,ok_range+ok_length+b'ETag: "a"\r\nETag: "b"\r\n']:
                self.calls.clear()
                def stop(raw,n):
                    raise subprocess.TimeoutExpired(["gh"],55,output=first+conflict+close)
                self.error=stop
                with self.assertRaises(T.ReadFailure):self.fetch()
                self.assertEqual(self.calls,[(0,65535)])
            self.calls.clear()
            def conflict_on_second(raw,n):
                if n==1:return response(raw)
                header=(first+b"Content-Range: bytes 65536-131071/530632\r\n"+ok_length+
                        b'ETag: "different"\r\n'+close)
                raise subprocess.TimeoutExpired(["gh"],55,output=header)
            self.error=conflict_on_second
            with self.assertRaises(T.ReadFailure):self.fetch()
            self.assertEqual(self.calls,[(0,65535),(65536,131071)])
        self.calls.clear()
        def incomplete(raw,n):
            if n==1:
                raise subprocess.TimeoutExpired(["gh"],55,output=first+b"Content-Range: bytes 0-655")
            return response(raw)
        self.error=incomplete
        self.assertEqual(self.fetch(),DATA)
        self.assertEqual(len(self.calls),10)
        self.assertEqual(self.calls[:2],[(0,65535)]*2)

    def test_digest(self):
        self.error=lambda raw,n:response(raw[:-1]+b'!' if n==4 else raw)
        with self.assertRaisesRegex(ValueError,"digest"):self.fetch()
        self.assertEqual(len(self.calls),9)

    def test_identity_before_read(self):
        for change in [dict(expired=None),dict(expired=0),dict(id=0),
                       dict(workflow_run=dict(self.asset["workflow_run"],id=98))]:
            with self.assertRaises(ValueError):G.read_zip(dict(self.asset,**change),self.run)
        self.assertFalse(self.calls)

    def test_no_write_interface(self):
        for bad in ("https://other.invalid", "../", "repos/other", "POST /deploy"):
            with self.assertRaises(T.ReadFailure):T.fetch(bad)
        self.assertFalse(self.calls)


if __name__=="__main__":unittest.main()
