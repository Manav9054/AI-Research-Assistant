import os
from dotenv import load_dotenv
from openai import OpenAI, APIConnectionError, APIStatusError

load_dotenv()

DEFAULT_OLLAMA_BASE_URL = "http://localhost:11434/v1"
DEFAULT_MODEL_NAME = "gemma3:1b"
DEFAULT_TIMEOUT_SECONDS = 120.0


def _get_client():
    base_url = os.getenv("OLLAMA_BASE_URL", DEFAULT_OLLAMA_BASE_URL).strip()
    api_key = os.getenv("OLLAMA_API_KEY", "ollama").strip() or "ollama"
    timeout = float(os.getenv("OLLAMA_TIMEOUT", str(DEFAULT_TIMEOUT_SECONDS)))

    return OpenAI(
        base_url=base_url,
        api_key=api_key,
        timeout=timeout
    )


def generate_response(
    prompt,
    system_message="You are an AI research assistant.",
    temperature=0.2
):
    if not prompt or not str(prompt).strip():
        raise ValueError("Prompt cannot be empty.")

    model_name = os.getenv("OLLAMA_MODEL", DEFAULT_MODEL_NAME).strip() or DEFAULT_MODEL_NAME
    client = _get_client()

    try:
        response = client.chat.completions.create(
            model=model_name,
            messages=[
                {"role": "system", "content": system_message},
                {"role": "user", "content": str(prompt)}
            ],
            temperature=temperature
        )
    except APIConnectionError as exc:
        raise RuntimeError(
            f"Could not connect to Ollama at '{client.base_url}'. "
            "Make sure Ollama is running locally ('ollama serve') and try again."
        ) from exc
    except APIStatusError as exc:
        raise RuntimeError(
            f"Ollama API returned status {exc.status_code} for model '{model_name}'. "
            f"Verify the model is pulled ('ollama pull {model_name}') and try again."
        ) from exc

    choices = getattr(response, "choices", None) or []
    if not choices or not choices[0].message or not choices[0].message.content:
        raise RuntimeError(f"Model '{model_name}' returned an empty response.")

    return choices[0].message.content.strip()