"""Serve Playwright requests through Flask's test client on isolated hosts."""

import base64
import json
import sys

from app import create_app

client = create_app().test_client()
for line in sys.stdin:
    d = json.loads(line)
    r = client.open(d["path"], method=d["method"], data=d["data"], headers=d["headers"])
    print(
        json.dumps(
            {
                "status": r.status_code,
                "contentType": r.content_type,
                "body": base64.b64encode(r.data).decode(),
                "csrf": c.value
                if (c := client.get_cookie("csrf_access_token"))
                else None,
            }
        ),
        flush=True,
    )
