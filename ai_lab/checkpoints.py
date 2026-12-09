"""Tenant-scoped durable checkpoints with compare-and-swap updates."""
import sqlite3
class Checkpoints:
    def __init__(self,path):
        self.db=sqlite3.connect(path)
        self.db.execute("CREATE TABLE IF NOT EXISTS checkpoints(tenant TEXT, session TEXT, version INTEGER, state TEXT, PRIMARY KEY(tenant,session))")
    def create(self,tenant,session,state):
        with self.db:
            self.db.execute("INSERT INTO checkpoints VALUES (?,?,0,?)",(tenant,session,state))
    def resume(self,tenant,session):
        row=self.db.execute("SELECT version,state FROM checkpoints WHERE tenant=? AND session=?",(tenant,session)).fetchone()
        if row is None:
            raise LookupError("session unavailable")
        return row
    def save(self,tenant,session,version,state):
        with self.db:
            return self.db.execute("UPDATE checkpoints SET version=version+1,state=? WHERE tenant=? AND session=? AND version=?",(state,tenant,session,version)).rowcount==1
    def close(self):
        self.db.close()
