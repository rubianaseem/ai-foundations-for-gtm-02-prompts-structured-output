# AI Foundations for GTM, Lesson 2: Prompts and Structured Output

**Make a model answer in JSON you can validate, retry with feedback, and send to a person when it still fails, using messy inbound leads. About five minutes, no API key.**

Built by Rubia Naseem, GTM Engineer (12+ yrs CRM/RevOps, HubSpot & Salesforce).

Lesson 2 of 8 in my beginner series *AI foundations for GTM, RevOps and Marketing Ops*. Synthetic data. The model here is a scripted simulation, not real AI.

## Why I made this

Most "classify my leads with AI" demos stop when the model returns something that looks right. In a real form queue, the answer sometimes arrives wrapped in chat, missing a field, or with a category you never defined. One public builder describes it like this: "Sometimes it adds a friendly sentence, invents a fourth category, or wraps the JSON in markdown, and your parser falls over" ([@SlimMaxOnChain on X, 6 Dec 2026](https://x.com/SlimMaxOnChain/status/2129593292727750951)). Anthropic's docs list the same failure modes: parsing errors, "Missing required fields" and "Inconsistent data types" ([structured outputs](https://platform.claude.com/docs/en/build-with-claude/structured-outputs)).

Anyone can also type instructions meant for the model into your form. This lesson shows the safe loop on data that looks like a real form queue.

## What you'll learn

- How to write a **prompt** that keeps your instructions apart from untrusted lead text
- What a **JSON schema** and an **enum** are, and why a fixed list of answers beats free text
- How **validation** catches wrapped, missing, mistyped, invalid and cut-off replies
- How **bounded retries with feedback** work, and why you then **fail closed** to a human review queue instead of guessing
- Why a **prompt injection** in a form field must be handled in code, not by asking nicely

## Where each step runs

1. **GitHub** stores the code and the synthetic leads.
2. **Your terminal** (Mac Terminal or the Cursor terminal) runs `lesson.py`. No API key needed.
3. **Optional Claude** (step 9) runs through this same code, only with `--claude` and `ANTHROPIC_API_KEY` set.
4. **In real tools,** the review queue and routes would feed a person, a HubSpot task list or a separate approved workflow.
5. **No CRM writes.** This code has no HubSpot or Salesforce client and makes no network calls unless you opt into Claude.

## Quick start

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt   # nothing to install for the core lesson
python lesson.py                  # add --pause to stop between steps
python -m unittest discover -s tests -t .
```

## Example output (real run, simulated model, synthetic data)

```
  L-004:
     attempt 1: rejected - missing required field 'reason'
     attempt 2: valid
     -> accepted after 2 attempts: prospect (medium) -> sdr_queue
  L-010:
     attempt 1: rejected - JSON is cut off before it closes
     attempt 2: rejected - JSON is cut off before it closes
     attempt 3: rejected - JSON is cut off before it closes
     -> FAIL CLOSED to human review: invalid after 3 attempts: JSON is cut off before it closes

  final result: status=review, segment=(none), route=human_review_queue
  leads classified:            11
  valid on first try:          4
  valid after JSON extraction: 1
  valid after retry:           3
  sent to human review:        3
```

The "model" replays replies I wrote by hand, so these counts describe my script, not Claude. The injected lead (L-009) went to review even though the simulated model obeyed it.

## Try it yourself

1. Add `vendor_pitch` to the allowed categories. What breaks, and where?
2. Set `MAX_ATTEMPTS = 1`. Where do the retried leads end up?

Exercises: [docs/EXERCISES.md](docs/EXERCISES.md). Answers: [docs/ANSWERS.md](docs/ANSWERS.md).

## Common beginner mistakes

- **Retrying forever.** Cap attempts, then ask a person.
- **Letting the model choose the route.** Keep routing in a table you control.
- **Relying on the prompt to stop injection.** Enforce it in code.

More in [docs/WALKTHROUGH.md](docs/WALKTHROUGH.md).

## Human review

Every lead the code cannot trust goes to `output/lesson2_review_queue.csv` with a reason. A person decides. Nothing is sent or written automatically.

## Where you'll see this for real

- [crm-import-failclosed-gate](https://github.com/rubianaseem/crm-import-failclosed-gate): invalid rows are held, not guessed.
- [consent-failclosed-send-guard](https://github.com/rubianaseem/consent-failclosed-send-guard): fail closed before sending.
- [hubspot-form-spam-triage-agent](https://github.com/rubianaseem/hubspot-form-spam-triage-agent): messy form triage.
- [inbound-lead-router-n8n-to-python](https://github.com/rubianaseem/inbound-lead-router-n8n-to-python): inbound routing as code.
- [deal-evidence-engine](https://github.com/rubianaseem/deal-evidence-engine): model output counts only when evidence backs it.

## Series index

1. [What a language model actually does](https://github.com/rubianaseem/ai-foundations-for-gtm-01-what-an-llm-does)
2. Prompts and structured output (JSON schemas, validation, retries) for classifying inbound leads (this lesson)
3. [Tools and function calling (read-only CRM lookup)](https://github.com/rubianaseem/ai-foundations-for-gtm-03-tools-function-calling)
4. [Embeddings and retrieval (similar accounts, past deals, RAG over a playbook)](https://github.com/rubianaseem/ai-foundations-for-gtm-04-embeddings-retrieval)
5. [Agents and loops (plan, act, observe, stop conditions) on lead routing](https://github.com/rubianaseem/ai-foundations-for-gtm-05-agents-loops)
6. [Evals for beginners (gold set, baseline, held-out, why a number can lie)](https://github.com/rubianaseem/ai-foundations-for-gtm-06-evals-for-beginners)
7. [Guardrails and human approval (fail closed, approval bound to a hash, prompt injection in CRM notes)](https://github.com/rubianaseem/ai-foundations-for-gtm-07-guardrails-human-approval)
8. [MCP for GTM](https://github.com/rubianaseem/ai-foundations-for-gtm-08-mcp-for-gtm)

Previous lesson: [1, What a language model actually does](https://github.com/rubianaseem/ai-foundations-for-gtm-01-what-an-llm-does). Next lesson: [3, Tools and function calling](https://github.com/rubianaseem/ai-foundations-for-gtm-03-tools-function-calling).

## More

- [SETUP.md](SETUP.md): setup, HubSpot form export, optional Claude, troubleshooting
- [docs/WALKTHROUGH.md](docs/WALKTHROUGH.md): the code explained line by line
- [docs/DETAILS.md](docs/DETAILS.md): API cost assumptions, stack swaps, production gaps
- [docs/EXERCISES.md](docs/EXERCISES.md) and [docs/ANSWERS.md](docs/ANSWERS.md)
