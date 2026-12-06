"""Сравнение двух моделей на общедоступных серверах Hugging Face Spaces."""

import argparse
from datetime import datetime, timezone
import json
from time import perf_counter
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from experiment import PROMPT, ROOT, load_examples, load_results, parse_label
from metrics import write_report


OUTPUT = ROOT / "results" / "spaces"
PHOTO_ROOT = (
    "https://raw.githubusercontent.com/Bankin1/praktika-3-samolety/"
    "70ef0c5d1299084ef5790398233986abfb11bdff"
)
SPACES = {
    "qwen": {
        "model": "Qwen/Qwen3-VL-2B-Instruct",
        "space": "Slait/Caption_Qwen-vl",
        "revision": "e5f38d9d6d91c1a3e9ba6ce2fbd1e4a9bad68c92",
        "url": "https://slait-caption-qwen-vl.hf.space",
        "max_tokens": 32,
        "temperature": 0.1,
        "top_p": 1.0,
        "top_k": 1,
        "seed": 42,
    },
    "smol": {
        "model": "HuggingFaceTB/SmolVLM-500M-Instruct",
        "space": "aliroohan179/image",
        "revision": "067b5920ba936afdf954b0f1afcf74cbfac810c2",
        "url": "https://aliroohan179-image.hf.space",
        "max_tokens": 500,
        "temperature": "model default",
    },
}


def request(url, data=None):
    headers = {"User-Agent": "AircraftClassificationPractice/1.0"}
    if data is not None:
        headers["Content-Type"] = "application/json"
    body = None if data is None else json.dumps(data).encode("utf-8")
    return urlopen(Request(url, data=body, headers=headers), timeout=120)


def gradio_call(url, args):
    """Отправляет запрос в Gradio и читает финальное событие из потока."""
    with request(url, {"data": args}) as response:
        event_id = json.load(response)["event_id"]

    with request(f"{url}/{event_id}") as stream:
        event = ""
        for raw in stream:
            line = raw.decode("utf-8").rstrip("\r\n")
            if line.startswith("event: "):
                event = line.removeprefix("event: ")
            elif line.startswith("data: ") and event == "complete":
                return json.loads(line.removeprefix("data: ")), event_id
            elif line.startswith("data: ") and event in ("error", "unexpected_error"):
                raise RuntimeError(f"Gradio завершился ошибкой. {line.removeprefix('data: ')}")
    raise RuntimeError("Соединение с Gradio закрылось до получения ответа.")


def prepare_image(row):
    """Указывает неизменяемый адрес того же снимка в публичном репозитории."""
    return {"path": f"{PHOTO_ROOT}/{row['image']}", "meta": {"_type": "gradio.FileData"}}


def ask_qwen(space, row):
    url = f"{space['url']}/gradio_api/call/process_single_image"
    args = [
        prepare_image(row), PROMPT, space["model"], space["max_tokens"],
        space["temperature"], space["top_p"], space["top_k"], space["seed"],
    ]
    (answer,), event_id = gradio_call(url, args)
    if answer.lower().startswith(("error ", "ошибка ", "生成描述时出错")):
        raise RuntimeError(answer)
    return answer, event_id


def ask_smol(space, row):
    body = {"messages": [{"role": "user", "content": [
        {"type": "image_url", "image_url": {"url": prepare_image(row)["path"]}},
        {"type": "text", "text": PROMPT},
    ]}]}
    with request(f"{space['url']}/chat", body) as response:
        result = json.load(response)
    if result["model"] != "SmolVLM-500M-Instruct" or result["device"] != "cpu":
        raise RuntimeError("API вернуло неожиданные сведения о модели или оборудовании.")
    return result["response"], None


def run_model(key, examples, config):
    path = OUTPUT / f"{key}.jsonl"
    saved = load_results(path, config, examples)
    ask = ask_qwen if key == "qwen" else ask_smol
    with path.open("a", encoding="utf-8") as file:
        if file.tell() == 0:
            file.write(json.dumps(config, ensure_ascii=False) + "\n")
            file.flush()
        for row in examples:
            if row["id"] in saved:
                continue
            started = perf_counter()
            answer, event_id = ask(config, row)
            record = {
                "id": row["id"],
                "image_sha256": row["image_hash"],
                "answer": answer,
                "prediction": parse_label(answer),
                "event_id": event_id,
                "seconds": round(perf_counter() - started, 3),
                "timestamp_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            }
            file.write(json.dumps(record, ensure_ascii=False) + "\n")
            file.flush()
            print(f"{key:5} {row['id']} → {record['prediction']:8} {record['seconds']:6.2f} с", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", choices=tuple(SPACES), help="Запустить одну модель.")
    parser.add_argument("--report-only", action="store_true", help="Пересчитать отчёт без запросов.")
    args = parser.parse_args()

    examples = load_examples()
    configs = {
        key: {
            **space,
            "backend": "spaces",
            "prompt": PROMPT,
            "photo_root": PHOTO_ROOT,
        }
        for key, space in SPACES.items()
    }
    if not args.report_only:
        OUTPUT.mkdir(parents=True, exist_ok=True)
        for key in (args.model,) if args.model else SPACES:
            run_model(key, examples, configs[key])
        if args.model:
            return

    runs = {
        key: load_results(OUTPUT / f"{key}.jsonl", config, examples)
        for key, config in configs.items()
    }
    for key, records in runs.items():
        print(f"{key}: {len(records)}/{len(examples)}")
    if not all(len(records) == len(examples) for records in runs.values()):
        raise ValueError("Для отчёта нужны ответы обеих моделей на все 30 фотографий.")
    print(write_report(examples, runs, {key: space["model"] for key, space in SPACES.items()}, OUTPUT))


if __name__ == "__main__":
    try:
        main()
    except HTTPError as exc:
        raise SystemExit(f"Сервер вернул HTTP {exc.code}. {exc.read(700).decode(errors='replace')}") from None
    except (OSError, ValueError, RuntimeError, KeyError) as exc:
        raise SystemExit(str(exc)) from None
