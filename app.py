"""
ddb-hello-py — Daari secrets-binding smoke test app.

A minimal FastAPI app that proves a DynamoDB-backed service binding made
its way into a running pod's environment via `c2a daari secrets bind`.

Required environment variables (all fail-fast at import time if missing):
    AWS_ACCESS_KEY_ID
    AWS_SECRET_ACCESS_KEY
    AWS_REGION
    DDB_TABLE_NAME
Optional:
    (none)

Endpoints:
    GET /            simple HTML landing page linking to /table-check
    GET /table-check writes then reads back a marker item, returns JSON
"""
import os
import sys
from datetime import datetime, timezone

import boto3
from botocore.exceptions import ClientError
from fastapi import FastAPI
from fastapi.responses import HTMLResponse, JSONResponse

REQUIRED_ENV_VARS = (
    "AWS_ACCESS_KEY_ID",
    "AWS_SECRET_ACCESS_KEY",
    "AWS_REGION",
    "DDB_TABLE_NAME",
)


def _check_required_env() -> None:
    """Fail loudly (and immediately) if any required env var is missing.

    This is intentional: a silently-missing binding is exactly the bug
    class this demo app exists to surface (coordinator#187). Better to
    crash on boot with a clear message than to serve requests that will
    fail confusingly later at connection time.
    """
    missing = [name for name in REQUIRED_ENV_VARS if not os.environ.get(name)]
    if missing:
        sys.stderr.write(
            "FATAL: ddb-hello-py is missing required environment variable(s): "
            f"{', '.join(missing)}\n"
            "These should come from a Daari service binding "
            "(see `c2a daari secrets bind`). Refusing to start.\n"
        )
        raise SystemExit(1)


_check_required_env()

AWS_ACCESS_KEY_ID = os.environ["AWS_ACCESS_KEY_ID"]
AWS_SECRET_ACCESS_KEY = os.environ["AWS_SECRET_ACCESS_KEY"]
AWS_REGION = os.environ["AWS_REGION"]
DDB_TABLE_NAME = os.environ["DDB_TABLE_NAME"]

app = FastAPI(title="ddb-hello-py")


@app.get("/", response_class=HTMLResponse)
def root() -> str:
    return f"""<!doctype html>
<html>
  <head><title>ddb-hello-py</title></head>
  <body style="font-family: sans-serif; max-width: 640px; margin: 4rem auto;">
    <h1>ddb-hello-py</h1>
    <p>Daari secrets-binding smoke test app.</p>
    <p>Configured to talk to table <code>{DDB_TABLE_NAME}</code> in <code>{AWS_REGION}</code>.</p>
    <p><a href="/table-check">GET /table-check</a> &mdash; writes and reads back
       a marker item.</p>
  </body>
</html>
"""


@app.get("/table-check")
def table_check():
    try:
        resource = boto3.resource(
            "dynamodb",
            region_name=AWS_REGION,
            aws_access_key_id=AWS_ACCESS_KEY_ID,
            aws_secret_access_key=AWS_SECRET_ACCESS_KEY,
        )
        table = resource.Table(DDB_TABLE_NAME)
        marker_id = "ddb-hello-py-marker"
        now = datetime.now(timezone.utc).isoformat()
        table.put_item(Item={"id": marker_id, "checkedAt": now})
        item = table.get_item(Key={"id": marker_id}).get("Item")
        return JSONResponse({
            "ok": True,
            "table": DDB_TABLE_NAME,
            "region": AWS_REGION,
            "item": item,
        })
    except ClientError as e:  # noqa: BLE001 - deliberately broad: surface any failure as ok:false
        return JSONResponse({"ok": False, "error": str(e)}, status_code=500)
    except Exception as e:  # noqa: BLE001
        return JSONResponse({"ok": False, "error": str(e)}, status_code=500)
