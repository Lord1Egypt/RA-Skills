# Engine: browser-use

[browser-use](https://github.com/browser-use/browser-use) (MIT, Python) gives an LLM agent a headless Chromium and lets it decide what to click from a natural-language task, so it can find broken flows a fixed script would miss. It works on any web frontend, and on Tauri apps through their Vite dev server (for example `http://localhost:1420`), where the native shell stays out of reach.

The safety gate and reporting rule in `SKILL.md` apply unchanged. Paths below are relative to the `e2e-verify` skill directory. Pinned versions: browser-use 0.13.x, Playwright 1.60–1.61.

## Setup

Needs Python 3.11+, `uv`, and an LLM (below).

```bash
bash scripts/browser-use/setup.sh
```

The script creates a venv in `~/AppData/Local/browser-use/` (Windows) or `~/.browser-use/` (macOS, Linux), installs browser-use, Playwright and Chromium, writes `activate.sh`, and copies `config.py` and `verify_template.py` into the venv folder. Then `source <that folder>/activate.sh` before each session. It loads keys from `~/.env` and `./.env`, and it unsets `PYTHONPATH`, because another application's global `PYTHONPATH` leaks into the venv and breaks it with `ModuleNotFoundError: No module named 'pydantic_core._pydantic_core'`.

## The LLM

`config.py` picks the provider from the standard environment variable: `OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, `GEMINI_API_KEY`, `DASHSCOPE_API_KEY`, `GROQ_API_KEY` or `OPENROUTER_API_KEY`, in that order when several are set, and local Ollama when none is. Override it with `BROWSER_USE_LLM_KEY` plus `BROWSER_USE_LLM_BASE_URL`, and choose a model with `BROWSER_USE_LLM_MODEL`. Any OpenAI-compatible endpoint works. Keep keys in the environment, not in test scripts.

What renders in the page is sent to that provider, and a run is an agent loop of 5–15 steps, often 10K–50K tokens. A local or cheap model is enough for a smoke test.

## Run a check

1. Confirm the dev server responds.
2. Copy `scripts/browser-use/verify_template.py`, set `TARGET_URL`, `TASK` and `MAX_STEPS`, and run it. It imports `config.py`, runs headless, and prints the result and the steps taken.
3. Read the report as input, not a verdict.

Write the task as numbered steps with the expected outcome of each and what to report. A vague task ("test the checkout flow") gets a wander, not a check:

```python
TASK = """
Go to http://localhost:3000. Verify the product catalog:
1. Confirm at least 3 products are listed
2. Click "Add to Cart" on the first product
3. Navigate to the cart and verify the item appears
4. Verify the cart total is displayed
5. Report any console errors or broken images
"""
```

For assertions you can check in code, pass a Pydantic model as `output_model_schema` and parse the result:

```python
class CheckoutResult(BaseModel):
    order_placed: bool
    order_total: str
    errors_found: list[str]

agent = Agent(task="Complete a checkout flow...", llm=llm, output_model_schema=CheckoutResult)
result = await agent.run()
parsed = CheckoutResult.model_validate_json(result.final_result())
```

For a mobile layout, pass a `BrowserProfile`. This emulates the viewport, not the real mobile engine:

```python
from browser_use.browser import BrowserProfile

profile = BrowserProfile(
    user_agent="Mozilla/5.0 (iPhone; CPU iPhone OS 17_0...)",
    window_size={"width": 390, "height": 844},
    device_scale_factor=3,
)
agent = Agent(task="...", llm=llm, browser_profile=profile)
```

To run several flows at once, start one `BrowserSession(browser_profile=BrowserProfile(keep_alive=True))`, pass it to each `Agent` as `browser_session`, gather their `run()` calls, and `kill()` the session at the end.

## Prove the script can fail

The agent's answers vary between runs, so a wrong-text assertion is a poor red. Point the script at a dead port (`http://localhost:9999`) and confirm it reports the failure, then at the live server and confirm success. That tests that the script surfaces failures, not that the agent notices every bug.

## In CI

A committed browser-use script (`tests/browser-use/`) can run in CI after `setup.sh` and `activate.sh`, but it is still a model walking the page. A regression-critical flow gets a Playwright test (Route B).

## Troubleshooting

| Problem | Fix |
|---|---|
| `ModuleNotFoundError: pydantic_core` | `unset PYTHONPATH` after activating |
| `401 Invalid API key` | Match the endpoint URL to the key's plan or region |
| Agent clicks the wrong element | Name it precisely: "click the 'Sign In' button at the top right" |
| Agent too slow | `use_vision=False` for DOM-only mode |
| Gemini: `frequency_penalty` error | Its OpenAI-compatible layer rejects the parameter: use another provider, or pass `frequency_penalty=0` |
| Extension popup or options page won't open | browser-use closes `chrome-extension://` pages. Use [chrome-extension.md](chrome-extension.md) |
