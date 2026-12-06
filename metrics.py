"""Расчёт метрик и построение отчёта по сохранённым ответам моделей."""

from collections import Counter
from statistics import median


LABELS = ("civilian", "military")
OUTPUTS = (*LABELS, "invalid")


def divide(numerator, denominator):
    return numerator / denominator if denominator else 0.0


def measure(examples, records):
    """Считает пары «эталон — предсказание» и вычисляет метрики."""
    counts = Counter((row["label"], records[row["id"]]["prediction"]) for row in examples)
    military_tp = counts["military", "military"]
    military_fp = counts["civilian", "military"]
    military_fn = counts["military", "civilian"] + counts["military", "invalid"]

    def f1(label):
        tp = counts[label, label]
        fp = sum(counts[other, label] for other in LABELS if other != label)
        fn = sum(counts[label, other] for other in OUTPUTS if other != label)
        return divide(2 * tp, 2 * tp + fp + fn)

    correct = sum(counts[label, label] for label in LABELS)
    invalid = sum(counts[label, "invalid"] for label in LABELS)
    return {
        "counts": counts,
        "correct": correct,
        "invalid": invalid,
        "accuracy": divide(correct, len(examples)),
        "precision": divide(military_tp, military_tp + military_fp),
        "recall": divide(military_tp, military_tp + military_fn),
        "f1_military": f1("military"),
        "macro_f1": sum(map(f1, LABELS)) / len(LABELS),
    }


def write_report(examples, runs, names, output):
    """Записывает сводку, матрицы ошибок и ссылки на ошибочные примеры."""
    hard = [row for row in examples if row["difficulty"] == "hard"]
    standard = [row for row in examples if row["difficulty"] == "standard"]
    total = len(examples)
    backend = {
        "hf": "Hugging Face Inference Providers",
        "spaces": "Hugging Face Spaces",
        "local": "локально, llama.cpp",
    }[output.name]
    lines = [
        "# Сравнение моделей",
        "",
        f"Способ запуска — {backend}. Две модели получили одни и те же {total} фотографий.",
        "",
        "| Модель | Верно | Accuracy | Precision (military) | Recall (military) | F1 (military) | Macro-F1 | Обычные | Сложные | Ответ вне формата | Медиана запроса, с |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    statistics = {key: measure(examples, records) for key, records in runs.items()}
    for key, records in runs.items():
        metrics = statistics[key]
        hard_correct = measure(hard, records)["correct"]
        standard_correct = measure(standard, records)["correct"]
        p50 = median(entry["seconds"] for entry in records.values())
        lines.append(
            f"| {names[key]} | {metrics['correct']}/{total} | {metrics['accuracy']:.1%} | "
            f"{metrics['precision']:.1%} | {metrics['recall']:.1%} | {metrics['f1_military']:.1%} | "
            f"{metrics['macro_f1']:.1%} | {standard_correct}/{len(standard)} | "
            f"{hard_correct}/{len(hard)} | {metrics['invalid']} | {p50:.2f} |"
        )

    lines.extend(["", "## Матрицы ошибок", ""])
    for key, metrics in statistics.items():
        lines.extend([
            f"**{names[key]}**",
            "",
            "| Эталон ↓ / ответ → | civilian | military | вне формата |",
            "| --- | ---: | ---: | ---: |",
        ])
        for label in LABELS:
            values = [str(metrics["counts"][label, prediction]) for prediction in OUTPUTS]
            lines.append("| " + " | ".join([label, *values]) + " |")
        lines.append("")

    lines.extend([
        "## Четыре исхода классификации",
        "",
        "Положительный класс — военный самолёт. TP и TN — верно распознанные военные и гражданские борта. "
        "FP — гражданский борт назван военным (ошибка I рода). "
        "FN — военный борт назван гражданским (ошибка II рода). "
        "Ответы вне формата считаются отдельно. При вычислении Recall и F1 они идут в пропуски истинного класса. "
        "[Материалы курса, первая часть, страницы 56–58](https://online-edu.mirea.ru/mod/resource/view.php?id=542815)",
        "",
        "| Модель | TP | TN | FP | FN | Вне формата |",
        "| --- | ---: | ---: | ---: | ---: | ---: |",
    ])
    for key, metrics in statistics.items():
        counts = metrics["counts"]
        values = [
            counts["military", "military"],
            counts["civilian", "civilian"],
            counts["civilian", "military"],
            counts["military", "civilian"],
            metrics["invalid"],
        ]
        lines.append("| " + " | ".join([names[key], *map(str, values)]) + " |")

    lines.extend([
        "",
        "## Ошибки моделей",
        "",
        "| № | Самолёт | Сложность | Эталон | " + " | ".join(names[key] for key in runs) + " |",
        "| --- | --- | --- | --- | " + " | ".join("---" for _ in runs) + " |",
    ])
    errors = 0
    for row in examples:
        ident = row["id"]
        predictions = [records[ident]["prediction"] for records in runs.values()]
        if all(prediction == row["label"] for prediction in predictions):
            continue
        errors += 1
        image_link = f"[{ident}](../../{row['image']})"
        difficulty = "сложный" if row["difficulty"] == "hard" else "обычный"
        values = [image_link, row["aircraft"], difficulty, row["label"], *predictions]
        lines.append("| " + " | ".join(values) + " |")
    if errors == 0:
        lines.append("| — | Ошибок в выборке нет | — | — | — | — |")

    logs = ", ".join(f"[{key}.jsonl]({key}.jsonl)" for key in runs)
    lines.extend(["", f"Полные ответы моделей — {logs}."])
    path = output / "summary.md"
    temp_path = path.with_suffix(".tmp")
    temp_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    temp_path.replace(path)
    return path
