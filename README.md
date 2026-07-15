# ddb-hello-py

[![Daari docs](https://img.shields.io/badge/Daari-docs-blue)](https://github.com/clue2solve/clue2app/tree/main/coordinator/docs/daari)

A tiny FastAPI + boto3 app that exists for one reason: to prove, end to
end, that `c2a daari secrets bind` actually wires a DynamoDB-shaped
Secret into a running pod's environment. It's a sibling demo to
[`pg-hello-py`](../pg-hello-py), covering the DynamoDB credential shape
instead of Postgres.

## What this is

- `GET /` — friendly HTML landing page, links to `/table-check`
- `GET /table-check` — creates a DynamoDB resource using
  `AWS_ACCESS_KEY_ID` / `AWS_SECRET_ACCESS_KEY` / `AWS_REGION` from the
  environment, writes a marker item to `DDB_TABLE_NAME`, reads it back,
  and returns:
  - success: `{"ok": true, "table": "...", "region": "...", "item": {...}}`
  - failure: `{"ok": false, "error": "..."}` with HTTP 500

The app **fails fast at startup** (`SystemExit(1)` with a clear stderr
message) if any of the four required env vars is missing. That's
deliberate — a silently-missing binding is exactly the failure mode this
app exists to catch, so we'd rather crash loudly on boot than serve
requests against vars that were never set.

Paketo auto-detects the `Procfile` (`web: uvicorn app:app --host 0.0.0.0
--port $PORT`) — no `server.py`/Node concerns, this is a pure Python
buildpack app.

## Prereqs

- `c2a` CLI installed and authenticated (`c2a login`)
- An active project set (`c2a project use <name>` — check with
  `c2a project show`)
- A reachable DynamoDB table (any disposable dev table works) with a
  simple string partition key named `id`, and an IAM user/role you're
  willing to paste credentials for into a Daari Secret

## Manual walkthrough

1. **Confirm your active project**:

   ```bash
   c2a project show
   ```

2. **Create the Daari Secret** holding the DynamoDB credentials:

   ```bash
   c2a daari secrets create ddb-hello-creds \
     --from-literal AWS_ACCESS_KEY_ID=<key-id> \
     --from-literal AWS_SECRET_ACCESS_KEY=<secret> \
     --from-literal AWS_REGION=<region> \
     --from-literal DDB_TABLE_NAME=<table>
   ```

   Note the `k8sName` printed in the output (in parentheses) — that's what
   `daari secrets bind` takes as its second argument, not the display name
   you typed.

3. **Deploy the app** from this directory's git remote (or any fork/mirror
   of it):

   ```bash
   c2a app create ddb-hello-py -g <git-url-for-this-repo-or-a-fork>
   ```

4. **Bind the secret to the app**:

   ```bash
   c2a daari secrets bind ddb-hello-py <k8sName-from-step-2>
   ```

   This writes the `ddb-hello-py-service-binding` Secret's `C2A_SYSTEM_ENV`
   JSON (the platform's runtime binding contract — variables / secrets /
   bindings all serialized together) and additive-patches the ksvc's
   `envFrom` to reference it. The platform init step unpacks that JSON
   into plain env vars before `app.py` starts, so this app never parses
   `C2A_SYSTEM_ENV` itself — it just reads `AWS_ACCESS_KEY_ID` etc. from
   `os.environ` as shown above.

5. **Wait for the new revision to become Ready**, then verify:

   ```bash
   c2a app show ddb-hello-py -f url
   curl "$(c2a app show ddb-hello-py -f url)/table-check"
   ```

   Expect `{"ok":true,"table":"...","region":"...","item":{"id":"ddb-hello-py-marker","checkedAt":"..."}}`.

## Namespace gotcha

`c2a daari secrets create` uses the CLI's **active project's namespace**
with no override flag and no warning. If you're not sure which project is
active, secrets can land in the wrong namespace and go undetected until a
bind silently fails to find them. Always run `c2a project show` first.

## No automated e2e script

Unlike `pg-hello-py`, this demo has no `e2e.sh`. Standing up a real
DynamoDB table + IAM credentials isn't something we want to automate
against in CI-style runs; see [`NOTE.md`](./NOTE.md) for details. Use the
manual walkthrough above.
