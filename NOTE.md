# Why no e2e.sh

`pg-hello-py` ships an `e2e.sh` because a disposable Postgres instance is
cheap and safe to script against (e.g. `docker run postgres`).

This demo (`ddb-hello-py`) is deliberately **manual-only**: exercising it
for real requires a live AWS account, a DynamoDB table, and IAM
credentials. We don't want a demo script creating real cloud resources
(or requiring committers to have AWS credentials on hand) as part of
routine testing.

Follow the manual walkthrough in [`README.md`](./README.md) instead. If a
scripted e2e path becomes valuable later (e.g. against DynamoDB Local or a
long-lived shared dev table), it should live in its own follow-up rather
than be bolted on here.
