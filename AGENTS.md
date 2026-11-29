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
- Behaviors first. I give the expected answers, you write them as pytest tests, show them failing, then write the code.
- I decide the test cases and their expected answers. Never change an expected answer to make a test pass.
- When something breaks, show the full error before changing anything.

## How I learn

- I am new to Python. I have completed up to 14.1 of https://agentfactory.panaversity.org/building-ai-workers/programming-fundamentals/ and I update this number as I learn.
- Write only with what I have learned. If something new would really help, stop and tell me its name in one line. I decide.
- When the code uses something new, show me that piece first and ask me to predict what it does. Stay quiet while I guess. Then run it, and explain a line only when I ask.
