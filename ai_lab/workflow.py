"""Durable local investigation workflow; no external side effects."""
import sqlite3,json,hashlib
from ai_lab.contracts import validate,allow_tool

class Workflow:
    def __init__(self,path):
        self.db=sqlite3.connect(path)
        self.db.execute("CREATE TABLE IF NOT EXISTS jobs (tenant TEXT, id TEXT, digest TEXT, result TEXT, PRIMARY KEY(tenant,id))")
    def close(self):
        self.db.close()
    def run(self,request,key,permissions,scopes,records):
        validate(request,permissions)
        if not isinstance(key,str) or not 1<=len(key)<=128: raise ValueError("invalid key")
        if not allow_tool("usage.read",scopes): raise PermissionError("tool denied")
        if len(records)>10000: raise ValueError("record budget exceeded")
        digest=hashlib.sha256(json.dumps([request.domain,request.query,request.roles],separators=(",",":")).encode()).hexdigest()
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            row=self.db.execute("SELECT digest,result FROM jobs WHERE tenant=? AND id=?",(request.tenant,key)).fetchone()
            if row:
                if row[0]!=digest: raise ValueError("idempotency conflict")
                return json.loads(row[1])
            seen=set()
            duplicates=set()
            for record in records:
                if record["tenant"]!=request.tenant: continue
                event=record["id"]
                if event in seen: duplicates.add(event)
                seen.add(event)
            result={"duplicates":sorted(duplicates),"unique_events":len(seen),"mode":"read-only","roles":list(request.roles)}
            self.db.execute("INSERT INTO jobs VALUES (?,?,?,?)",(request.tenant,key,digest,json.dumps(result)))
            return result
