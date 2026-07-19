"""
Lekce 1 - LLM API connection: tool calling proti lokálně běžícímu LLM.

Skript se přes OpenAI-kompatibilní API připojí k lokálnímu modelu (LM Studio /
Ollama / llama.cpp), vystaví mu tool `get_fx_rate` a když si model o volání toolu
požádá, vrátí mu předdefinovanou hodnotu ze skriptu (žádná reálná data).

Spuštění:
    python main.py                       # použije výchozí prompt
    python main.py "What is EURUSD?"     # vlastní prompt

Konfigurace přes env proměnné (viz .env.example):
    LLM_BASE_URL   výchozí http://localhost:1234/v1  (LM Studio; Ollama = :11434/v1)
    LLM_MODEL      výchozí qwen3-8b                  (musí umět function calling)
    LLM_API_KEY    výchozí "none"                    (lokální server klíč neřeší)
"""

import json
import os
import sys

from openai import OpenAI

# --- Konfigurace lokálního LLM endpointu ---
BASE_URL = os.environ.get("LLM_BASE_URL", "http://localhost:1234/v1")
MODEL = os.environ.get("LLM_MODEL", "qwen3-8b")
API_KEY = os.environ.get("LLM_API_KEY", "none")  # lokální servery klíč nekontrolují

client = OpenAI(base_url=BASE_URL, api_key=API_KEY)


# --- Předdefinované FX kurzy, které tool vrací (mock hodnoty ze skriptu) ---
FX_RATES = {
    "EURUSD": 1.0850,
    "GBPUSD": 1.2720,
    "USDJPY": 156.30,
    "USDCZK": 23.15,
    "EURCZK": 25.12,
    "XAUUSD": 2365.40,
}
DEFAULT_RATE = 1.0000


def get_fx_rate(pair: str) -> dict:
    """Vrátí předdefinovaný FX kurz pro daný pár. Nesahá na žádné reálné API."""
    # Normalizace: "eur/usd", "EUR-USD", "eurusd" -> "EURUSD"
    key = pair.upper().replace("/", "").replace("-", "").replace("_", "").replace(" ", "")
    rate = FX_RATES.get(key, DEFAULT_RATE)
    return {"pair": pair, "rate": rate}


# --- Definice toolu (OpenAI function-calling formát) ---
tools = [
    {
        "type": "function",
        "function": {
            "name": "get_fx_rate",
            "description": "Retrieves current FX rate for the given FX pair",
            "parameters": {
                "type": "object",
                "properties": {
                    "pair": {
                        "type": "string",
                        "description": "FX pair for which a rate is retrieved",
                    }
                },
                "required": ["pair"],
            },
        },
    },
]

# Mapa jméno toolu -> Python funkce, kterou reálně zavoláme
available_functions = {
    "get_fx_rate": get_fx_rate,
}


def main() -> None:
    user_prompt = " ".join(sys.argv[1:]) or "What is the current USDJPY rate?"

    messages = [
        {
            "role": "system",
            "content": "You are a helpful FX assistant. Use the get_fx_rate tool to look up FX rates.",
        },
        {"role": "user", "content": user_prompt},
    ]

    # 1. kolo — model se může rozhodnout, že chce zavolat tool
    response = client.chat.completions.create(
        model=MODEL,
        messages=messages,
        tools=tools,
        tool_choice="auto",
    )
    message = response.choices[0].message

    print("--- 1. odpověď modelu ---")
    print(message)

    # Model tool nezavolal → rovnou odpověděl textem
    if not message.tool_calls:
        print("\nModel tool nezavolal, přímá odpověď:")
        print(message.content)
        return

    # Do historie přidáme asistentovu zprávu s tool_calls (musí předcházet 'tool' zprávám)
    messages.append(message)

    # Vyřídíme každý požadovaný tool call — vrátíme předdefinovanou hodnotu ze skriptu
    for tool_call in message.tool_calls:
        function_name = tool_call.function.name
        function_args = json.loads(tool_call.function.arguments or "{}")
        print(f"\n--- Model žádá tool: {function_name}({function_args}) ---")

        function_to_call = available_functions.get(function_name)
        if function_to_call is None:
            result = {"error": f"unknown tool: {function_name}"}
        else:
            result = function_to_call(**function_args)

        print(f"--- Předdefinovaná hodnota ze skriptu: {result} ---")

        messages.append(
            {
                "role": "tool",
                "tool_call_id": tool_call.id,
                "name": function_name,
                "content": json.dumps(result),
            }
        )

    # 2. kolo — model dostane výsledek toolu a zformuluje finální odpověď
    final_response = client.chat.completions.create(model=MODEL, messages=messages)
    print("\n--- Finální odpověď modelu ---")
    print(final_response.choices[0].message.content)


if __name__ == "__main__":
    main()
