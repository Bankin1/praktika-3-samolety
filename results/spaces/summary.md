# Сравнение моделей

Способ запуска — Hugging Face Spaces. Две модели получили одни и те же 30 фотографий.

| Модель | Верно | Accuracy | Precision (military) | Recall (military) | F1 (military) | Macro-F1 | Обычные | Сложные | Ответ вне формата | Медиана запроса, с |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Qwen/Qwen3-VL-2B-Instruct | 27/30 | 90.0% | 100.0% | 80.0% | 88.9% | 89.9% | 14/14 | 13/16 | 0 | 25.69 |
| HuggingFaceTB/SmolVLM-500M-Instruct | 24/30 | 80.0% | 76.5% | 86.7% | 81.2% | 79.9% | 12/14 | 12/16 | 0 | 70.27 |

## Матрицы ошибок

**Qwen/Qwen3-VL-2B-Instruct**

| Эталон ↓ / ответ → | civilian | military | вне формата |
| --- | ---: | ---: | ---: |
| civilian | 15 | 0 | 0 |
| military | 3 | 12 | 0 |

**HuggingFaceTB/SmolVLM-500M-Instruct**

| Эталон ↓ / ответ → | civilian | military | вне формата |
| --- | ---: | ---: | ---: |
| civilian | 11 | 4 | 0 |
| military | 2 | 13 | 0 |

## Четыре исхода классификации

Положительный класс — военный самолёт. TP и TN — верно распознанные военные и гражданские борта. FP — гражданский борт назван военным (ошибка I рода). FN — военный борт назван гражданским (ошибка II рода). Ответы вне формата считаются отдельно. При вычислении Recall и F1 они идут в пропуски истинного класса. [Материалы курса, первая часть, страницы 56–58](https://online-edu.mirea.ru/mod/resource/view.php?id=542815)

| Модель | TP | TN | FP | FN | Вне формата |
| --- | ---: | ---: | ---: | ---: | ---: |
| Qwen/Qwen3-VL-2B-Instruct | 12 | 15 | 0 | 3 | 0 |
| HuggingFaceTB/SmolVLM-500M-Instruct | 13 | 11 | 4 | 2 | 0 |

## Ошибки моделей

| № | Самолёт | Сложность | Эталон | Qwen/Qwen3-VL-2B-Instruct | HuggingFaceTB/SmolVLM-500M-Instruct |
| --- | --- | --- | --- | --- | --- |
| [07](../../data/images/aircraft-07.jpg) | McDonnell Douglas MD-11F | обычный | civilian | civilian | military |
| [11](../../data/images/aircraft-11.jpg) | Airbus A320 | обычный | civilian | civilian | military |
| [15](../../data/images/aircraft-15.jpg) | Boeing 767-300F | сложный | civilian | civilian | military |
| [18](../../data/images/aircraft-18.jpg) | Airbus A330 MRTT Voyager | сложный | military | civilian | civilian |
| [25](../../data/images/aircraft-25.jpg) | Canadair CL-415 | сложный | civilian | civilian | military |
| [26](../../data/images/aircraft-26.jpg) | Gulfstream C-37A | сложный | military | civilian | military |
| [28](../../data/images/aircraft-28.jpg) | Boeing C-32A | сложный | military | civilian | military |
| [30](../../data/images/aircraft-30.jpg) | Boeing P-8A Poseidon | сложный | military | military | civilian |

Полные ответы моделей — [qwen.jsonl](qwen.jsonl), [smol.jsonl](smol.jsonl).
