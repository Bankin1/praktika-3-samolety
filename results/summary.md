# Практика № 3. Сравнение локального и облачного запуска

Задача — определить по фотографии, военный самолёт или гражданский. Оба прогона используют одну [выборку из 30 фотографий](../data/dataset.csv), по 15 на класс, и одну инструкцию с ответами `military` и `civilian`. Из них 14 кадров обычные и 16 сложные. Моделям показывали по одному снимку, без эталонной метки. Accuracy показывает долю верных ответов, Macro-F1 — среднее F1 двух классов.

| Среда | Модель | Верно | Accuracy | Macro-F1 | Обычные | Сложные |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Локально | Qwen3-VL-2B-Instruct | 26/30 | 86,7% | 86,6% | 14/14 | 12/16 |
| Локально | SmolVLM-500M-Instruct | 15/30 | 50,0% | 33,3% | 7/14 | 8/16 |
| Hugging Face Spaces | Qwen3-VL-2B-Instruct | 27/30 | 90,0% | 89,9% | 14/14 | 13/16 |
| Hugging Face Spaces | SmolVLM-500M-Instruct | 24/30 | 80,0% | 79,9% | 12/14 | 12/16 |

## Методика из лекций

Оценка следует разделу «Оценка качества классификации» в первой части лекций МИРЭА (страницы 56–58). Положительный класс — военный самолёт. Если гражданский борт назван военным, это ложная тревога (FP, ошибка I рода). Если военный борт назван гражданским, это пропуск (FN, ошибка II рода). В обоих подробных отчётах приводятся TP, TN, FP, FN, Accuracy, Precision, Recall и F1. Macro-F1 дополнительно показывает средний результат по двум классам. [Материалы курса](https://online-edu.mirea.ru/mod/resource/view.php?id=542815)

В облачном прогоне Qwen приняла [военный Voyager № 18](../data/images/aircraft-18.jpg) за гражданский самолёт. Это ошибка II рода. SmolVLM назвала [гражданский пожарный CL-415 № 25](../data/images/aircraft-25.jpg) военным. Это ошибка I рода.

## Режимы эксперимента

- [Локальный отчёт и ошибки](local/summary.md). Qwen и SmolVLM запускались через llama.cpp с квантованными весами GGUF. Исходные ответы — [Qwen](local/qwen.jsonl) и [SmolVLM](local/smol.jsonl).
- [Облачный отчёт и ошибки](spaces/summary.md). Те же семейства моделей запускались через публичные CPU Spaces Hugging Face без платных кредитов. Исходные ответы — [Qwen](spaces/qwen.jsonl) и [SmolVLM](spaces/smol.jsonl). [Пространство Qwen](https://huggingface.co/spaces/Slait/Caption_Qwen-vl) · [Пространство SmolVLM](https://huggingface.co/spaces/aliroohan179/image)

Облачные результаты получены через API приложений Hugging Face Spaces. У отдельного сервиса Hugging Face Inference Providers действуют собственные правила оплаты. [API Spaces](https://huggingface.co/docs/hub/spaces-api-endpoints) · [Тарифы Inference Providers](https://huggingface.co/docs/inference-providers/pricing)

В CPU Space для Qwen использовались веса FP32, температура 0,1, `top_k=1` и предел 32 токена. Сервер преобразовывал входной снимок в JPEG перед передачей модели. В CPU Space для SmolVLM использовались веса BF16, настройки генерации по умолчанию и предел сервера 500 токенов. В локальном прогоне предел был 16 токенов. Различия в результатах отражают выбранные реализации моделей и настройки эксперимента. Время облачного запроса включает передачу по сети и ожидание на сервере.

## Пересчёт без новых запросов

```bash
python3 experiment.py --backend local --report-only
python3 spaces_run.py --report-only
```

Код локального запуска и Inference Providers — [experiment.py](../experiment.py). Код обращений к CPU Spaces — [spaces_run.py](../spaces_run.py). Метрики и матрицы ошибок считает [metrics.py](../metrics.py).
