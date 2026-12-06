# Setup

## 1. Get the code and make a virtual environment

```bash
git clone https://github.com/rubianaseem/ai-foundations-for-gtm-02-prompts-structured-output.git
cd ai-foundations-for-gtm-02-prompts-structured-output
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Python 3.10 or newer. `requirements.txt` installs nothing; the core lesson uses only the standard library. A virtual environment is a private folder of Python packages so this project does not touch the rest of your machine.

## 2. Run the sample lesson

```bash
python lesson.py            # about 5 minutes to read; add --pause to stop between steps
python -m unittest discover -s tests -t .
```

No API key is needed. The model is a scripted simulation and the output says so. Files are written to `output/` on your machine only.

## 3. Optional: real Claude in step 9

```bash
pip install -r requirements-optional.txt
export ANTHROPIC_API_KEY=your-key-here     # never commit a key
python lesson.py --claude
```

This makes billed API calls: one per lead plus any retries. The default model is `claude-haiku-4-5`; set `ANTHROPIC_MODEL` to change it after checking Anthropic's current model list. `.env.example` lists the variables, but the code reads real environment variables only, not the file. The Claude path is tested only with a scripted fake client; I have not run it live for this lesson.

## 4. Use your own data (for example HubSpot form submissions)

1. In HubSpot, open Marketing, then Forms, pick a form, open Submissions and export to CSV. (Menu names change; look for the form submissions export.)
2. Make a copy and rename the columns to `lead_id, first_name, last_name, email, company, job_title, message`, or edit `load_leads` in `classifier.py` to read your headers.
3. Do not commit real lead data to a public repo. Keep the file outside the repo or in a git-ignored folder.
4. Run `python lesson.py --csv path/to/your.csv`. With the default simulation, ids that are not in the script will fail with a KeyError, because the scripted model only knows the sample leads. Use `--claude` for your own rows.

## 5. Extending it with an AI coding tool

Open the folder in Cursor, Claude Code, Codex CLI or Grok and ask in plain words, for example: "Add a fourth field called `intent` with values `buying`, `researching`, `none` to the schema and update the tests." Then run the tests yourself. Keep the rules: schema first, validator in code, bounded retries, fail closed, no CRM writes.

## Troubleshooting

- **`python: command not found`**: use `python3`.
- **`KeyError: 'L-0xx'` with your own CSV**: the scripted model only knows the sample leads. See step 4.
- **`ANTHROPIC_API_KEY is not set`**: export it in the same terminal, or run without `--claude`.
- **`No module named anthropic`**: run `pip install -r requirements-optional.txt` inside the venv.
- **Garbled non-English text in Windows terminals**: set `PYTHONUTF8=1`.
- **Tests fail after you edit `SCRIPT` or the sample CSV**: the tests check exact counts (11 classified, 4 first try, 1 extracted, 3 after retry, 3 review). Update both or revert.
