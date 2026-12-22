#!/usr/bin/env python3
"""One fake signup must not stop the email. Run: python3 crypto/test_send_list_check.py"""
import contextlib
import io
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import send  # noqa: E402

fail = 0


def ck(name, ok):
    global fail
    print(("  ok   " if ok else "  FAIL ") + name)
    fail += not ok


def run(contacts, broken=False):
    calls = []

    def fake(url, data=None, headers=None, method=None, retries=4):
        calls.append((method, url))
        if method == "GET":
            if broken:
                raise RuntimeError("HTTP 500")
            return {"data": contacts}
        return {"id": "b1"}
    send.http = fake
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        send.send_email("k", "seg", "f", "s", "h", "t", "n")
    return calls, out.getvalue()


for e in ("a@example.com", "a@EXAMPLE.org", "a@m.example.net", "a@x.test"):
    ck("reserved: " + e, send.is_reserved(e))
for e in ("a@gmail.com", "a@myexample.com", "a@test.com", "", None):
    ck(f"left alone: {e!r}", not send.is_reserved(e))

calls, out = run([{"id": "1", "email": "real@gmail.com"}, {"id": "2", "email": "fake@example.com"}])
deletes = [u for m, u in calls if m == "DELETE"]
ck("only the fake contact is removed, from this list only",
   deletes == ["https://api.resend.com/contacts/2/segments/seg"])
ck("removed before the broadcast is created",
   [m for m, _ in calls] == ["GET", "DELETE", "POST", "POST"])
ck("no address is printed", "@" not in out)
calls, _ = run([], broken=True)
ck("a failed check does not stop the send", [m for m, _ in calls] == ["GET", "POST", "POST"])

print("FAILED" if fail else "all passed")
sys.exit(1 if fail else 0)
