# agents-triage-demo

A small triage agent built with the OpenAI Agents SDK. It routes each homework question to one of two specialist agents (history or math). It runs on the Groq free tier, with the open-weight model `openai/gpt-oss-20b`, and is built to play with limits: small `max_tokens`, a capped number of turns, and token usage printed after every run.

## How it works

- `Homework triage` reads the question and hands it off to `History tutor` or `Math tutor`.
- If no specialist fits, the triage agent replies `Out of scope`.
- `max_tokens=300` is set on every agent and `max_turns=3` on the run.
- After each run the program prints who answered, the handoff reason, and the usage (requests, input, output, total tokens, reasoning tokens).

Stack: Python 3.12, `openai-agents==0.27.0`, Groq (Free plan, no billing), tracing disabled (no OpenAI key). Developed and run in Google Cloud Shell.

## Run locally

Set the key without echoing it or saving it in shell history:

    read -rs GROQ_API_KEY
    export GROQ_API_KEY

Install and run:

    python3 -m venv .venv
    source .venv/bin/activate
    pip install -r requirements.txt
    python agent.py "What is 12 times 15?"

If no question is given, the default is "Who was the first president of the United States?".

## Run with Docker

    docker build -t agents-triage-demo .
    docker run --rm -e GROQ_API_KEY agents-triage-demo "What is 12 times 15?"

If `GROQ_API_KEY` is not set in the session, the program stops with `KeyError: 'GROQ_API_KEY'`.

## What I observed

Example runs, all with `max_tokens=300`:

| Question | Answered by | Requests | Total tokens |
| --- | --- | --- | --- |
| Who was the first president of the United States? | History tutor | 2 | 528 |
| What is 12 times 15? | Math tutor | 2 | 596 to 647 (3 runs) |
| Give me a recipe for pancakes | Homework triage (`Out of scope`) | 1 | 274 to 305 |

Things I ran into while building it:

1. **Empty handoff schema fails on Groq.** A plain handoff sends a tool schema with empty `properties`. Groq answered with a 400 error (`'required' present but 'properties' is missing`). Adding `input_type` with one field (`reason`) fixed it. As a bonus, the model writes why it chose the specialist, which is printed as `handoff reason`.
2. **Without an input filter, the specialist did not answer.** After the handoff it replied with only its own name (`Math tutor`), or kept acting as the triage agent ("Let me hand this off..."). With `input_filter=remove_all_tools` on the handoffs, the specialists answered the actual question. I read this as the specialist being confused by the handoff tool call and result left in its history; I did not test other explanations.
3. **Triage instructions decide what happens out of scope.** With "Route each homework question to the right specialist", the triage agent wrote the pancake recipe itself (cut at 300 tokens, 504 total). After adding "Do not answer it yourself. If no specialist fits, say: Out of scope." it replied `Out of scope` in one request. The change added about 16 input tokens.
4. **Reasoning tokens count as output.** `reasoning_tokens` is part of `output_tokens`, not on top of it. For example, 213 of 295 output tokens in one run. A short visible answer can still cost many tokens.
5. **A low `max_tokens` can produce no answer.** For a two-part question ("In what year did Newton publish his laws, and what is 17 plus 25?") with `max_tokens=300`, the run ended with `finish_reason='length'` and no text. My guess is that the model's reasoning used the whole limit, but I did not measure it.
6. **Answer format varies.** The same math question sometimes came back with LaTeX, sometimes in plain text.

## Groq Free plan limits

From the Groq console (Limits page) for `openai/gpt-oss-20b`: 10 requests per minute, 100 requests per day, 8K tokens per minute, 200K tokens per day. The 8K is per minute across all calls, not per call. A handoff run uses 2 requests, so the daily limit allows roughly 50 questions.

## Ideas for next steps

- Compare a good, a vague and an empty `handoff_description` to see how much the triage choice depends on it (the tool name already contains the agent name).
- Try `max_tokens` values such as 50, 150 and 600, and `max_turns` 1 and 2, and record where answers break.
- Retry the two-part question with a higher `max_tokens`, and catch `ModelBehaviorError` to print a clean message instead of a traceback.
- Add "plain text, no LaTeX" to the specialist instructions for a stable format.
- Check more answers against another source, and add a session (`SQLiteSession`) to see how tokens grow across turns.

## Files

- `agent.py`: the three agents and the run.
- `Dockerfile`, `requirements.txt`: container setup.
- `.github/workflows/docker-build.yml`: builds the image on every push (it does not run the agent, since there is no key in CI).
