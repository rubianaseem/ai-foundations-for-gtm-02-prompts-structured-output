# Details

## API cost assumptions

The default run makes no API calls and costs nothing. Only `python lesson.py --claude` calls Anthropic.

I have no access to anyone's billing account, so these are assumptions, not measurements:

- Prompt size, measured from this repo: the system prompt is 809 characters and a lead message is 174 to 368 characters. At an assumed 4 characters per token that is about 250 to 300 input tokens. The reply is a small JSON object, assumed under 80 output tokens (`max_tokens=300` caps it).
- Default model `claude-haiku-4-5`. Anthropic's pricing page ([platform.claude.com/docs/en/about-claude/pricing](https://platform.claude.com/docs/en/about-claude/pricing), checked 6 Dec 2026) lists Claude Haiku 4.5 at $1 per million input tokens and $5 per million output tokens.
- One call: about 300 x $1/1,000,000 + 80 x $5/1,000,000 = about $0.0007.
- A retry resends the conversation plus the rejected reply and the feedback, so assume about 500 input tokens. If the simulated run's 16 calls happened with real Claude (an assumption, since real replies will differ), the upper estimate is 16 x (500 x $1/1,000,000 + 80 x $5/1,000,000), about $0.014, roughly one and a half US cents.
- Prices and tokenizers change. Check the page before relying on this.

Anthropic also documents a structured outputs feature that constrains replies to a JSON schema ([platform.claude.com/docs/en/build-with-claude/structured-outputs](https://platform.claude.com/docs/en/build-with-claude/structured-outputs)). It reduces malformed output, but this lesson keeps its own validator because validation, retry caps and review rules still belong in your code, and the same code then works with any provider.

## Stack-swap table

| This lesson uses | Swap for | What changes |
|---|---|---|
| Scripted simulation | Claude via `--claude`, or another SDK wrapped as `model(system, messages) -> str` | Real replies, same validator and loop |
| Hand-written `validate()` | `jsonschema` library, or `pydantic` models | Fuller JSON Schema support and better error messages; keep the "errors become feedback" idea |
| Prompt asks for JSON | Provider structured-output or tool-use features | Fewer malformed replies; still validate |
| CSV in `data/` | HubSpot form submissions export, Salesforce Web-to-Lead report | Rename columns; see SETUP.md |
| `output/lesson2_review_queue.csv` | A review sheet, HubSpot task list or ticket queue created by a separate approved workflow | A person still decides; this code never writes |
| Regex injection scanner | A maintained classifier, allow-lists of expected content, human spot checks | Better recall; still not a guarantee |

## Customise for your stack

- **Your segments:** edit `SEGMENTS`, the definitions in `SYSTEM_PROMPT`, and `ROUTES` together.
- **Your fields:** add them to `SCHEMA` (for example `intent` as an enum). Keep `additionalProperties: false` so surprise fields are rejected.
- **Your thresholds:** change which confidence values go to review in `classify`.
- **Your placeholders:** add values like "TBD" to `EMPTY_MARKERS`.
- **Your attempt cap:** `MAX_ATTEMPTS`. Two retries is a teaching default, not a researched optimum.

## Honest production gaps

- The default model is a script. It shows how validation and retries behave. It says nothing about how often a real model fails, and the counts in this repo (4 first try, 1 extracted, 3 after retry, 3 review) are properties of my script, not of Claude.
- The Claude path is tested only with a scripted fake client. I have not run it live for this lesson.
- The validator is a small subset of JSON Schema. Use a library for anything serious.
- The injection scanner is a short pattern list. It misses rephrased attacks (exercise 4) and can flag harmless messages that happen to contain a pattern, which costs a review, not a wrong route. Real defence is layered: least privilege (this code has no write path), never acting on a model reply alone for high-impact steps, and human approval.
- Confidence values come from the model's own words and are not calibrated. "high" is not a measured probability.
- No evaluation: there is no labelled set to measure accuracy. That is lesson 6.
- No dedupe beyond identical lowercased email, no PII handling, no logging policy, no rate limits or timeouts.
- The sample has 12 synthetic rows. Real exports bring encodings, volumes and edge cases not tested here.
