# Lekce 1 — LLM API connection (tool calling)

Skript se přes OpenAI-kompatibilní API připojí k **lokálně běžícímu LLM**, vystaví
mu tool `get_fx_rate` a když si model o volání toolu požádá, vrátí mu
**předdefinovanou hodnotu ze skriptu** (žádná reálná data).

## Předpoklady

1. Běžící lokální LLM server s OpenAI-kompatibilním endpointem:
   - **LM Studio** — načtený model + spuštěný local server (výchozí `http://localhost:1234/v1`)
   - nebo **Ollama** — `ollama serve` (endpoint `http://localhost:11434/v1`)
2. Model, který **umí function/tool calling** (např. `llama3.1`, `qwen2.5`, `gemma`…).

## Spuštění

```bash
# instalace závislostí (uv)
uv sync

# výchozí prompt
uv run python main.py

# vlastní prompt
uv run python main.py "What is the current EURUSD rate?"
```

Bez `uv`:

```bash
pip install openai
python main.py
```

## Konfigurace

Přes env proměnné (viz `.env.example`):

| Proměnná       | Výchozí                      | Význam                                   |
| -------------- | ---------------------------- | ---------------------------------------- |
| `LLM_BASE_URL` | `http://localhost:1234/v1`   | endpoint (Ollama = `…:11434/v1`)         |
| `LLM_MODEL`    | `qwen3-8b`                   | název modelu (musí umět tool calling)    |
| `LLM_API_KEY`  | `none`                       | lokální server klíč obvykle neřeší       |

## Jak to funguje

1. **1. kolo** — pošle prompt + definici toolu, `tool_choice="auto"`.
2. Pokud model vrátí `tool_calls`, skript zavolá `get_fx_rate(pair)` a vrátí
   předdefinovaný kurz z dictu `FX_RATES` (fallback `1.0000`).
3. Výsledek se přidá jako `role: "tool"` zpráva zpět do historie.
4. **2. kolo** — model dostane výsledek toolu a zformuluje finální odpověď.
