# Five-minute quick start

## No installation

To type in English letters, open the web page and start typing. To check a translation, open **Check a translation**, choose a language, and select **Copy prompt for any AI**. Paste it into any chatbot, then paste the answer back to check it. **Find a language** looks up what is known about any language.

## With an AI assistant

1. Install [Python](https://www.python.org/downloads/) 3.10 or later.
2. In this folder, run:

```bash
pip install -e ".[server]"
```

3. Connect it. For Claude Code:

```bash
claude mcp add langrules -- langrules serve
```

4. Ask: "Which language is this, and do the numbers survive in this translation?"

The connector has 20 tools. They only read. For assistants on the web, see [HOSTING.md](HOSTING.md).

## In your own code

```bash
python examples/check_translation.py
python examples/compare_prices.py
```

For web pages, open `examples/web.html` through a local server. It uses `docs/lib/panini.mjs`, which has no dependencies. The files are described in `docs/api/openapi.json`.

## What has been tested

| Route | Tested? |
|---|---|
| Python code, web pages and JavaScript library | Yes, by automatic tests and in Chromium |
| Connector tools | Yes, through the official MCP Python library |
| Two Claude models making word forms with the rules | One small test. See the test results page |
| Claude using the connector, or ChatGPT, DeepSeek or Gemini using any of this | **Not run** |
| Other browsers, phones and screen readers | **Not run** on real devices |
