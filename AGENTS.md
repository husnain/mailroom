# Mailroom

## What this is

MezbanPOS is a restaurant management system. Mailroom is a command-line tool for
its newsletter: it reads subscribers, checks an issue, and sends it to a practice
mail server. Newsletter content should reflect MezbanPOS and restaurant
management, not an unrelated product or business.

## Rules

- One module per job. Only the commands module prints.
- Use uv for everything: running code, adding packages, running tests.
- Never use a real person's email address. Use addresses at @example.com, and @resend.dev for practice sends.
- Commit and push after every step.
- Every change goes on a branch and arrives as a pull request.
- Behaviors first. I give the expected answers, you write them as pytest tests, show them failing, then write the code.
- I decide the test cases and their expected answers. Never change an expected answer to make a test pass.
- Tests first: the preview must not repeat the subject.
- A pull request shows its evidence: the real output of pytest, pyright, and mailroom check.
- When something breaks, show the full error before changing anything.
- Every function has type hints on all parameters and the return value.
- pyright must be clean. Fix the call, not the hint.
- Pass Subscriber and Issue objects around, never raw rows or raw text.
- Data from outside goes through the model before any code uses it.
- Report every problem with its row and field. No traceback for a user's mistake.

## Sending

The API key and server address come from the environment (`RESEND_API_KEY`, `RESEND_API_URL`).
Sending works only against localhost.
Handle each HTTP status on purpose. Never retry a 4xx.

Retry only what can succeed later: connection failure, timeout, 429, and 5xx.
Never retry a permanent client error (any other 4xx). At most 3 attempts, with growing waits between them.

Every send has an idempotency key derived from the issue subject and the recipient address.
The key makes retries safe: the server treats a duplicate key as the same request and returns the same result instead of sending a second email.

`send_plan(plan, latency)` sends sequentially, sleeping `latency` seconds before each request.
`send_plan_concurrent(plan, latency, limit)` sends with asyncio, at most `limit` at a time, results always in plan order.
Both return `(results, elapsed_seconds)`.

## How I learn

- I am new to Python. I have completed up to 15.6 of https://agentfactory.panaversity.org/building-ai-workers/programming-fundamentals/ and I update this number as I learn.
- Write only with what I have learned. If something new would really help, stop and tell me its name in one line. I decide.
- When the code uses something new, show me that piece first and ask me to predict what it does. Stay quiet while I guess. Then run it, and explain a line only when I ask.

## Vocabulary

- **subscriber**: a person who has opted in to receive the newsletter.
- **issue**: one edition of the newsletter, identified by its subject line.
- **send plan**: the list of (subscriber, issue) pairs that will be emailed in one run.

## Glossary note

MezbanPOS is spelled with a capital P, O, and S.
