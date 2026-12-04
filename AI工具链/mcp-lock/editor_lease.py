"""Cooperative local Unity Editor leases. Does not open, stop or control Unity."""
import argparse
import json
import os
from pathlib import Path
import secrets
import sqlite3
import sys
import time


def transaction(db, args, project, token, deadline):
    db.execute("BEGIN IMMEDIATE")
    try:
        now = time.time()
        db.execute("DELETE FROM owners WHERE expires <= ?", (now,))
        db.execute("DELETE FROM waiters WHERE until <= ?", (now,))
        owner = db.execute("SELECT token, task, expires, play FROM owners WHERE project=?", (project,)).fetchone()
        output = None
        if args.op == "status":
            queue = db.execute("SELECT task FROM waiters WHERE project=? ORDER BY seq", (project,)).fetchall()
            output = {"owner": owner[1] if owner else None, "expires": owner[2] if owner else None,
                      "reportedPlay": owner[3] if owner else None, "queue": [r[0] for r in queue]}
        elif args.op == "acquire":
            # Pollers refresh a short deadline so a killed waiter cannot hold the FIFO head.
            until = now + min(5, max(1, deadline - time.monotonic() + 1))
            db.execute("INSERT OR IGNORE INTO waiters(project,token,task,until) VALUES(?,?,?,?)",
                       (project, token, args.task, until))
            db.execute("UPDATE waiters SET until=? WHERE token=?", (until, token))
            head = db.execute("SELECT token FROM waiters WHERE project=? ORDER BY seq LIMIT 1", (project,)).fetchone()
            if not owner and head[0] == token:
                db.execute("INSERT INTO owners VALUES (?,?,?,?,?)", (project, token, args.task, now + args.ttl, "unknown"))
                db.execute("DELETE FROM waiters WHERE token=?", (token,))
                output = {"token": token, "expires": now + args.ttl, "reportedPlay": "unknown"}
            elif time.monotonic() >= deadline:
                db.execute("DELETE FROM waiters WHERE token=?", (token,))
                output = {"busy": True, "owner": owner[1] if owner else None}
        elif not owner or not secrets.compare_digest(owner[0].encode(), token.encode()):
            raise ValueError("A current owner token is required for this project.")
        elif args.op == "release":
            db.execute("DELETE FROM owners WHERE project=?", (project,))
            output = {"released": True}
        elif args.op == "renew":
            db.execute("UPDATE owners SET expires=? WHERE project=?", (now + args.ttl, project))
            output = {"expires": now + args.ttl}
        else:
            db.execute("UPDATE owners SET play=? WHERE project=?", (args.state, project))
            output = {"reportedPlay": args.state}
        db.commit()
        return output
    except BaseException:
        db.rollback()
        raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="op", required=True)
    for name in ("acquire", "status", "renew", "report", "release"):
        action = sub.add_parser(name)
        action.add_argument("--project", type=Path, default=Path.cwd())
        action.add_argument("--state-dir", type=Path, help="Shared state directory on this machine")
        if name == "acquire":
            action.add_argument("--task", required=True)
            action.add_argument("--wait", type=float, default=0)
        if name in ("acquire", "renew"):
            action.add_argument("--ttl", type=int, default=300)
        if name in ("renew", "report", "release"):
            action.add_argument("--token", required=True)
        if name == "report":
            action.add_argument("--state", choices=("started", "stopped"), required=True)
    args = parser.parse_args()
    if not 1 <= getattr(args, "ttl", 1) <= 86400 or not 0 <= getattr(args, "wait", 0) <= 3600:
        parser.error("Use ttl 1..86400 and wait 0..3600 seconds.")
    if args.op == "acquire" and not args.task.strip():
        parser.error("Provide a task label.")
    base = args.state_dir or Path(os.environ.get("LOCALAPPDATA") or
                                  os.environ.get("XDG_STATE_HOME") or Path.home()/".local/state") / "UnityDevelopTool"
    try:
        project = args.project.resolve(strict=True)
        if not (project / "ProjectSettings/ProjectVersion.txt").is_file():
            raise ValueError("Expected a Unity project root.")
        project_id = os.path.normcase(str(project))
        base.mkdir(parents=True, exist_ok=True)
        db = sqlite3.connect(str(base / "editor-leases.db"), timeout=5, isolation_level=None)
        try:
            db.execute("CREATE TABLE IF NOT EXISTS owners(project TEXT PRIMARY KEY, token TEXT, task TEXT, expires REAL, play TEXT)")
            db.execute("CREATE TABLE IF NOT EXISTS waiters(seq INTEGER PRIMARY KEY AUTOINCREMENT, project TEXT, token TEXT UNIQUE, task TEXT, until REAL)")
            token = getattr(args, "token", None) or secrets.token_hex(24)
            deadline = time.monotonic() + getattr(args, "wait", 0)
            while True:
                output = transaction(db, args, project_id, token, deadline)
                if output is not None:
                    print(json.dumps(output, ensure_ascii=False))
                    return 1 if output.get("busy") else 0
                time.sleep(min(.15, max(0, deadline - time.monotonic())))
        finally:
            db.close()
    except (OSError, ValueError, sqlite3.Error) as exc:
        parser.exit(2, str(exc) + "\n")


if __name__ == "__main__":
    sys.exit(main())
