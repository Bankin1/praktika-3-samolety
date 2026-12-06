"""Сравнение двух мультимодальных моделей на фотографиях самолётов."""

import argparse
import base64
from collections import Counter
import csv
from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
from time import perf_counter
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from metrics import write_report


ROOT = Path(__file__).resolve().parent
DATASET = ROOT / "data" / "dataset.csv"
HF_URL = "https://router.huggingface.co/v1/chat/completions"
LOCAL_URL = "http://127.0.0.1:8080/v1/chat/completions"
MODELS = {
    "hf": {
        "qwen": "Qwen/Qwen3-VL-8B-Instruct:parasail",
        "gemma": "google/gemma-3-4b-it:deepinfra",
    },
    "local": {
        "qwen": "Qwen3-VL-2B-Instruct-Q4_K_M",
        "smol": "SmolVLM-500M-Instruct-Q8_0",
    },
}
WEIGHTS = {
    "qwen": "Qwen/Qwen3-VL-2B-Instruct-GGUF; Q4_K_M, mmproj Q8_0",
    "smol": "ggml-org/SmolVLM-500M-Instruct-GGUF; Q8_0, mmproj Q8_0",
}
PROMPT = (
    "Classify the main airplane in the photo as military or civilian. "
    "Military means an aircraft operated by an armed force, including transport, "
    "patrol, and refueling variants. Civilian includes airline, private, commercial "
    "cargo, and civilian emergency-service aircraft. "
    "Reply with exactly one word: military or civilian."
)
TEMPERATURE = 0.0
MAX_TOKENS = 16


def load_examples():
    """Читает разметку и проверяет баланс классов."""
    with DATASET.open(encoding="utf-8", newline="") as file:
        rows = list(csv.DictReader(file))

    ids = {row["id"] for row in rows}
    labels = Counter(row["label"] for row in rows)
    if len(ids) != len(rows) or labels != {"military": 15, "civilian": 15}:
        raise ValueError("В выборке должно быть 30 уникальных снимков, по 15 на класс.")

    for row in rows:
        image = (ROOT / row["image"]).read_bytes()
        row["image_hash"] = sha256(image).hexdigest()
    return rows


def get_token():
    token = os.environ.get("HF_TOKEN", "").strip()
    if token:
        return token

    default = Path(os.environ.get("HF_HOME") or Path.home() / ".cache/huggingface") / "token"
    path = Path(os.environ.get("HF_TOKEN_PATH") or default).expanduser()
    if path.is_file():
        token = path.read_text(encoding="utf-8").strip()
    if not token:
        raise ValueError("Задайте HF_TOKEN или войдите в Hugging Face командой hf auth login.")
    return token


def parse_label(answer):
    word = answer.strip().strip(".!`'\"").lower()
    return word if word in ("military", "civilian") else "invalid"


def classify(row, model, url, token):
    """Отправляет JPEG и общую инструкцию, сохраняет исходный ответ модели."""
    image = base64.b64encode((ROOT / row["image"]).read_bytes()).decode("ascii")
    body = {
        "model": model,
        "messages": [{"role": "user", "content": [
            {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{image}"}},
            {"type": "text", "text": PROMPT},
        ]}],
        "temperature": TEMPERATURE,
        "max_tokens": MAX_TOKENS,
        "stream": False,
    }
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"

    request = Request(url, json.dumps(body).encode("utf-8"), headers)
    started = perf_counter()
    try:
        with urlopen(request, timeout=120) as response:
            result = json.load(response)
    except HTTPError as exc:
        detail = exc.read(1024).decode("utf-8", errors="replace")
        if token:
            detail = detail.replace(token, "[токен скрыт]")
        raise RuntimeError(f"Сервер вернул HTTP {exc.code} для {model}. {detail}") from None
    except URLError as exc:
        raise RuntimeError(f"Не удалось подключиться к {url}. {exc.reason}") from None

    choice = result["choices"][0]
    answer = choice["message"]["content"] or ""
    return {
        "id": row["id"],
        "image_sha256": row["image_hash"],
        "answer": answer,
        "prediction": parse_label(answer),
        "finish_reason": choice.get("finish_reason"),
        "response_model": result.get("model"),
        "request_id": result.get("id"),
        "seconds": round(perf_counter() - started, 3),
        "timestamp_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }


def make_run(backend, key):
    config = {
        "backend": backend,
        "model": MODELS[backend][key],
        "prompt": PROMPT,
        "temperature": TEMPERATURE,
        "max_tokens": MAX_TOKENS,
    }
    if backend == "local":
        config["weights"] = WEIGHTS[key]
        config["chat_template"] = "smolvlm" if key == "smol" else "model default"
    return config


def load_results(path, config, examples):
    """Читает сохранённые ответы и сверяет настройки и хеши снимков."""
    if not path.exists():
        return {}

    hashes = {row["id"]: row["image_hash"] for row in examples}
    with path.open(encoding="utf-8") as file:
        saved_config = json.loads(file.readline())
        if saved_config != config:
            raise ValueError(f"Настройки изменились. Переместите прежний журнал {path}.")

        records = {}
        for line in file:
            entry = json.loads(line)
            ident = entry["id"]
            if ident in records or hashes.get(ident) != entry["image_sha256"]:
                raise ValueError(f"Повторяющийся идентификатор или изменённый снимок {ident} в {path}.")
            records[ident] = entry
        return records


def run_model(backend, key, examples, output, limit):
    """Обрабатывает снимки, для которых ещё нет сохранённого ответа."""
    config = make_run(backend, key)
    path = output / f"{key}.jsonl"
    records = load_results(path, config, examples)
    pending = [row for row in examples[:limit] if row["id"] not in records]
    if not pending:
        return

    token = get_token() if backend == "hf" else None
    url = HF_URL if backend == "hf" else LOCAL_URL
    output.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as file:
        if file.tell() == 0:
            file.write(json.dumps(config, ensure_ascii=False) + "\n")
            file.flush()

        for row in pending:
            result = classify(row, config["model"], url, token)
            file.write(json.dumps(result, ensure_ascii=False) + "\n")
            file.flush()
            print(f"{key:5} {row['id']} → {result['prediction']:8} {result['seconds']:6.2f} с", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--backend", choices=("hf", "local"), default="hf",
                        help="Запуск через Hugging Face (hf) или локальный сервер (local).")
    parser.add_argument("--model", choices=("qwen", "gemma", "smol"), help="Запустить одну модель.")
    parser.add_argument("--limit", type=int, choices=range(1, 31), metavar="N",
                        help="Проверить запуск на первых N фотографиях для каждой модели.")
    parser.add_argument("--report-only", action="store_true",
                        help="Пересчитать отчёт по сохранённым ответам.")
    args = parser.parse_args()

    models = MODELS[args.backend]
    if args.model and args.model not in models:
        parser.error(f"Для режима {args.backend} доступны модели {', '.join(models)}.")

    examples = load_examples()
    output = ROOT / "results" / args.backend
    if not args.report_only:
        keys = (args.model,) if args.model else tuple(models)
        for key in keys:
            run_model(args.backend, key, examples, output, args.limit)

    runs = {
        key: load_results(output / f"{key}.jsonl", make_run(args.backend, key), examples)
        for key in models
    }
    for key, records in runs.items():
        print(f"{key}: {len(records)}/{len(examples)}")
    if all(len(records) == len(examples) for records in runs.values()):
        print(write_report(examples, runs, models, output))
    elif args.report_only:
        raise ValueError("Для отчёта нужны ответы обеих моделей на все 30 фотографий.")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, RuntimeError, KeyError, IndexError) as exc:
        sys.exit(str(exc))
