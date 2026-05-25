!pip install playwright huggingface_hub Pillow
# Installing the Chromium browser and system dependencies
!playwright install chromium
!playwright install-deps

import asyncio
import base64
from playwright.async_api import async_playwright, TimeoutError
from huggingface_hub import InferenceClient

print(" The environment is ready. Now insert the token into the second slot.")
# --- Settings ---
HF_TOKEN = "123"
WRITER_MODEL = "Qwen/Qwen2.5-Coder-32B-Instruct"

from huggingface_hub import InferenceClient
client = InferenceClient(token=HF_TOKEN)

import asyncio
import base64
from playwright.async_api import async_playwright, TimeoutError


# ---------- Writer ----------
async def ask_writer(task):
    print(" The writer generates code...")

    prompt = (
        f"Write only one line of Playwright code for the task: {task}. "
        "Format: await page.click('CSS_SELECTOR'). "
        "No explanations, no surrounding text, just a line of code."
    )

    response = client.chat_completion(
        model=WRITER_MODEL,
        messages=[{"role": "user", "content": prompt}],
        max_tokens=50
    )

    code = response.choices[0].message.content.strip()
    return code.replace("```python", "").replace("```", "").strip()


# ---------- Critic ----------
async def ask_critic(error, screenshot_b64):
    print(" The critic analyzes the mistake and the screenshot...")

    prompt = (
        f"error: {error}. "
        "The search button on Wikipedia did not press. "
        "Find the correct CSS selector for the search button on https://www.wikipedia.org/. "
        "Return only the string of the form: await page.click('CSS_SELECTOR'). "
        "Without explanation."
    )

    response = client.chat_completion(
        model=WRITER_MODEL,
        messages=[{"role": "user", "content": prompt}],
        max_tokens=50
    )

    fixed = response.choices[0].message.content.strip()
    return fixed.replace("```python", "").replace("```", "").strip()


# ---------- Main logic ----------
async def run_agent():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True, args=["--no-sandbox"])
        page = await browser.new_page()

        print(" Switch to Wikipedia...")
        await page.goto("https://www.wikipedia.org/")
        await page.fill("#searchInput", "Artificial intelligence")

        # The writer makes a mistake on purpose
        generated_code = "await page.click('#wrong-button-999')"
        print(f" Proposed code: {generated_code}")

        for attempt in range(2):
            try:
                print(f" Execution (attempt {attempt+1})...")

                # Executing code through exec
                local_vars = {"page": page}
                exec(f"async def _task(page):\n    {generated_code}", {}, local_vars)
                await local_vars["_task"](page)

                print(" SUCCESS! Button pressed.")
                break

            except Exception as e:
                print(" Error: button not found.")

                if attempt == 0:
                    screenshot = await page.screenshot()
                    screenshot_b64 = base64.b64encode(screenshot).decode("utf-8")

                    generated_code = await ask_critic(str(e), screenshot_b64)
                    print(f" The critic corrected to: {generated_code}")
                else:
                    print(" Failed to fix.")

        await browser.close()


# ---------- start ----------
await run_agent()
