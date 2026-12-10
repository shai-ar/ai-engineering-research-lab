"""Durable, single-use approval for a synthetic internal release request."""
import hashlib
import json
import sqlite3
import time
import uuid

class ApprovalStore:
    def __init__(self, path):
        self.db = sqlite3.connect(path)
        self.db.execute("""CREATE TABLE IF NOT EXISTS approvals(
            id TEXT PRIMARY KEY, tenant TEXT NOT NULL, digest TEXT NOT NULL,
            expires INTEGER NOT NULL, reviewer TEXT, consumed INTEGER DEFAULT 0)""")
        self.db.execute("""CREATE TABLE IF NOT EXISTS release_queue(
            approval TEXT PRIMARY KEY, tenant TEXT NOT NULL, digest TEXT NOT NULL)""")
        self.db.commit()

    @staticmethod
    def digest(artifact, environment):
        if (type(artifact) is not str or len(artifact) != 64
                or any(c not in "0123456789abcdef" for c in artifact)
                or environment != "sandbox"):
            raise ValueError("invalid release request")
        return hashlib.sha256(json.dumps(
            ["release-v1", artifact, environment], separators=(",", ":")
        ).encode()).hexdigest()

    def request(self, tenant, artifact, environment, now):
        key = uuid.uuid4().hex
        with self.db:
            self.db.execute("INSERT INTO approvals VALUES (?,?,?,?,NULL,0)",
                            (key, tenant, self.digest(artifact, environment), now+300))
        return key

    def approve(self, tenant, key, reviewer, now):
        # Reviewer identity and authorization must be established by the host.
        if not reviewer:
            raise PermissionError("reviewer required")
        with self.db:
            return self.db.execute(
                """UPDATE approvals SET reviewer=? WHERE id=? AND tenant=?
                AND expires>? AND reviewer IS NULL AND consumed=0""",
                (reviewer, key, tenant, now)).rowcount == 1

    def enqueue(self, tenant, key, artifact, environment, now):
        digest = self.digest(artifact, environment)
        with self.db:
            changed = self.db.execute(
                """UPDATE approvals SET consumed=1 WHERE id=? AND tenant=?
                AND digest=? AND expires>? AND reviewer IS NOT NULL AND consumed=0""",
                (key, tenant, digest, now)).rowcount
            if changed != 1:
                return False
            self.db.execute("INSERT INTO release_queue VALUES (?,?,?)",
                            (key, tenant, digest))
            return True

    def close(self):
        self.db.close()

def main():
    store = ApprovalStore(":memory:")
    now = int(time.time())
    artifact = "a"*64
    key = store.request("demo", artifact, "sandbox", now)
    before = store.enqueue("demo", key, artifact, "sandbox", now)
    store.approve("demo", key, "synthetic-reviewer", now)
    after = store.enqueue("demo", key, artifact, "sandbox", now)
    replay = store.enqueue("demo", key, artifact, "sandbox", now)
    print(json.dumps({"before_review": before, "queued": after, "replay": replay,
                      "deployed": False}))
    store.close()

if __name__ == "__main__":
    main()
