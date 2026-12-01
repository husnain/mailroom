# Mailroom Review Checklist

## Rules no test can catch

These require a human to verify by reading the PR.

- PR contains the real output of `pytest`, `pyright`, and `mailroom check` as evidence.
- Tests were written first and shown failing before the code was written.
- Expected answers came from the author, not adjusted to make a test pass.
- Every change arrives on a branch via pull request; nothing pushed directly to main.
- Newsletter content is about MezbanPOS and restaurant management, not an unrelated product.
- No real person's email address appears anywhere; only `@example.com` or `@resend.dev`.
- Only the `commands` module prints; no other module calls `print`.
- Each module does one job.
- When something broke, the full error was shown before anything was changed.

## Rules tools and tests cover

Confirm these pass in the PR evidence.

- `pyright` is clean with no errors.
- Every function has type hints on all parameters and the return value.
- `Subscriber` and `Issue` objects are passed around — no raw rows or raw text.
- Data from outside the system passes through the model before any code uses it.
- User mistakes are reported with their row and field; no traceback is shown to the user.
- Each HTTP status is handled explicitly; `4xx` responses are never retried.
- Retries happen only for connection failure, timeout, `429`, and `5xx`; at most 3 attempts with growing waits.
- Every send carries an idempotency key derived from the issue subject and the recipient address.
- `send_plan(plan, latency)` sends sequentially and returns `(results, elapsed_seconds)`.
- `send_plan_concurrent(plan, latency, limit)` sends concurrently up to `limit` at a time, results in plan order, and returns `(results, elapsed_seconds)`.
- The preview does not repeat the subject.
