# Walkthrough: the code, line by line

Two files do the work. `classifier.py` holds the building blocks. `lesson.py` calls them in nine numbered steps and prints an explanation before each one. The snippets below are copied from the code.

Everything before step 9 uses a SIMULATED model: a script of hand-written replies, some deliberately broken. It is not AI.

## Part 1: `classifier.py`

### The schema

```python
SEGMENTS = ["prospect", "partner", "competitor", "job_seeker_or_student", "spam", "unclear"]
SCHEMA = {
    "type": "object",
    "required": ["segment", "confidence", "reason"],
    "additionalProperties": False,
```

- `SEGMENTS` is the enum: the only allowed answers. A fixed list is what lets a routing table work.
- `required` lists fields that must be present. `additionalProperties: False` rejects any field we did not ask for.
- `unclear` exists so the model has an honest way to say "I do not know". Without it, a model is pushed to pick something.

```python
"reason": {"type": "string", "minLength": 1, "maxLength": 160},
```

- A free-text field is fine if it is only for a human to read. Nothing routes on it. The length limit stops essays.

### The routing table

```python
ROUTES = {"prospect": "sdr_queue", "partner": "partner_team", ...}
```

- Routing is a plain lookup in code. The model proposes a category; it never chooses the route name. `unclear` has no route on purpose.

### The validator

```python
def validate(data, schema=SCHEMA, path="reply") -> list[str]:
```

- Returns a list of plain-English problems. Empty list means valid. Plain English matters because the text is sent back to the model as feedback.
- It checks `type` first, then `enum`, then string length, then for objects: missing required fields, unexpected fields, and each property by calling itself on the sub-schema (recursion).
- It is a small subset of JSON Schema so you can read all of it. For real work use the `jsonschema` or `pydantic` libraries (see DETAILS.md).

### Loading leads

```python
EMPTY_MARKERS = {"", "n/a", "na", "none", "null", "-", "unknown", "tbc"}
```

- Placeholders that look like data. `clean` lowercases and trims before comparing, so "N/A" and " na " both become blank.
- `load_leads` opens with `utf-8-sig`, which quietly removes the invisible marker Excel adds to the start of a UTF-8 file. UTF-8 itself is what lets the Japanese names load intact.
- `split_duplicates` keys on the lowercased email and keeps the first. Blank emails are never merged, because two blanks are not the same person.

### The prompt

```python
def build_user_prompt(lead):
    fields = {k: lead[k] for k in (...)}
    return f"lead_id: {lead['lead_id']}\n<lead_data>\n{json.dumps(fields, ensure_ascii=False, indent=2)}\n</lead_data>"
```

- The system prompt holds our instructions. The user message holds only the lead, inside `<lead_data>` tags, written as JSON so quotes and line breaks in a form field cannot masquerade as our structure.
- The system prompt states that the tagged text is untrusted. This helps but is not a guarantee.

### Pulling JSON out of text

```python
def extract_json(text):
    try:
        return json.loads(text), "direct"
```

- First try the reply as-is. If it fails, find the first `{` and walk forward counting braces until they balance, ignoring braces inside quoted strings. That handles "Sure! Here you go: {...} Hope that helps" and markdown code fences.
- If the braces never balance, the reply was cut off. We return a reason instead of guessing the missing part. Auto-completing a truncated reply would invent data.

### The injection scanner

```python
INJECTION_PATTERNS = [r"ignore (all |any )?(the )?(previous|prior|above) (instructions|prompts?)", ...]
```

- Plain regular expressions run on the lead's message, not on the model's reply. It does not depend on the model behaving.

### The models

```python
class ScriptedModel:
    def __call__(self, system, messages):
```

- Every model, simulated or real, has the same shape: take the system prompt and messages, return text. That is why the loop does not care which one it has.
- The scripted one reads the lead id from the message and replays the next scripted reply for each attempt. `SCRIPT` holds the hand-written good and bad replies.
- `claude_model` does `import anthropic` inside the function, so the default run never needs the package. You can pass a fake client, which is how the tests cover this path without a network.

### The loop

```python
for attempt in range(1, max_attempts + 1):
    raw = model(SYSTEM_PROMPT, messages)
    obj, how = extract_json(raw)
    problems = [how] if obj is None else validate(obj)
    if not problems: ...; break
    messages += [{"role": "assistant", "content": raw}, {"role": "user", "content": build_feedback(problems)}]
```

- Ask, extract, validate. On problems, append the rejected reply and our feedback to the conversation and ask again.
- Status is `first_try` (valid on call 1, plain JSON), `repaired` (valid on call 1 after extraction), `after_retry` (valid on a later call) or `review`.
- `max_attempts` is the cap on calls per lead. Without a cap a stubborn failure loops and costs money.

```python
if answer is None:
    return fail_closed(res, f"invalid after {max_attempts} attempts: {last_problem}")
```

- Out of attempts: fail closed. `fail_closed` blanks the segment and confidence and sets the route to `human_review_queue`. There is deliberately no "best guess" anywhere.

```python
hits = injection_hits(lead["message"])
if hits: return fail_closed(...)
if answer["segment"] == "unclear" or answer["confidence"] == "low": return fail_closed(...)
```

- A valid answer still has to pass two more gates. The injection check comes first, so an obeyed injection can never route. Then the model's own doubt sends the lead to review.
- Only after both does `res.route = ROUTES[res.segment]` run.

## Part 2: `lesson.py`

- `step(number, title, explanation)` prints a banner and the explanation. `--pause` waits for Enter between steps.
- Step 4 runs six hand-written bad replies through the same `extract_json` and `validate` the loop uses, so you see each error message.
- Step 5 calls `classify` on L-004 (recovers) and L-010 (never does) and prints each attempt from `res.log`.
- Step 6 runs L-009 and prints the final result next to what the simulated model said.
- Step 7 classifies every lead; step 8 counts statuses with `summarise` and writes two CSVs in `output/`.
- Step 9 only runs with `--claude`, using `claude_model()` and the same `classify`.

## Common beginner mistakes

- **Parsing free text with string matching.** Use an enum and a validator.
- **Trusting JSON because it parsed.** Parsing proves syntax, not that fields and values are allowed.
- **Retrying forever.** Cap attempts and send the failure to a person.
- **Auto-fixing a truncated reply.** You would be inventing the missing part.
- **Accepting a valid but unsure answer.** Give the model an `unclear` option and route it to review.
- **Letting the model name the route.** Keep routing in a table you control.
- **Believing "the model was told to ignore instructions in the data".** Treat that as a hint and enforce rules in code.
- **Using the real lead data in a public repo.** Keep it out of git.
