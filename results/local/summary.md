# Сравнение моделей

Способ запуска — локально, llama.cpp. Две модели получили одни и те же 30 фотографий.

| Модель | Верно | Accuracy | Precision (military) | Recall (military) | F1 (military) | Macro-F1 | Обычные | Сложные | Ответ вне формата | Медиана запроса, с |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Qwen3-VL-2B-Instruct-Q4_K_M | 26/30 | 86.7% | 92.3% | 80.0% | 85.7% | 86.6% | 14/14 | 12/16 | 0 | 0.94 |
| SmolVLM-500M-Instruct-Q8_0 | 15/30 | 50.0% | 50.0% | 100.0% | 66.7% | 33.3% | 7/14 | 8/16 | 0 | 0.11 |

## Матрицы ошибок

**Qwen3-VL-2B-Instruct-Q4_K_M**

| Эталон ↓ / ответ → | civilian | military | вне формата |
| --- | ---: | ---: | ---: |
| civilian | 14 | 1 | 0 |
| military | 3 | 12 | 0 |

**SmolVLM-500M-Instruct-Q8_0**

| Эталон ↓ / ответ → | civilian | military | вне формата |
| --- | ---: | ---: | ---: |
| civilian | 0 | 15 | 0 |
| military | 0 | 15 | 0 |

## Четыре исхода классификации

Положительный класс — военный самолёт. TP и TN — верно распознанные военные и гражданские борта. FP — гражданский борт назван военным (ошибка I рода). FN — военный борт назван гражданским (ошибка II рода). Ответы вне формата считаются отдельно. При вычислении Recall и F1 они идут в пропуски истинного класса. [Материалы курса, первая часть, страницы 56–58](https://online-edu.mirea.ru/mod/resource/view.php?id=542815)

| Модель | TP | TN | FP | FN | Вне формата |
| --- | ---: | ---: | ---: | ---: | ---: |
| Qwen3-VL-2B-Instruct-Q4_K_M | 12 | 14 | 1 | 3 | 0 |
| SmolVLM-500M-Instruct-Q8_0 | 15 | 0 | 15 | 0 | 0 |

## Ошибки моделей

| № | Самолёт | Сложность | Эталон | Qwen3-VL-2B-Instruct-Q4_K_M | SmolVLM-500M-Instruct-Q8_0 |
| --- | --- | --- | --- | --- | --- |
| [01](../../data/images/aircraft-01.jpg) | Boeing 747-8I | обычный | civilian | civilian | military |
| [03](../../data/images/aircraft-03.jpg) | Airbus A380-861 | обычный | civilian | civilian | military |
| [05](../../data/images/aircraft-05.jpg) | Bombardier CRJ-900 | обычный | civilian | civilian | military |
| [07](../../data/images/aircraft-07.jpg) | McDonnell Douglas MD-11F | обычный | civilian | civilian | military |
| [09](../../data/images/aircraft-09.jpg) | Cessna 172N | обычный | civilian | civilian | military |
| [11](../../data/images/aircraft-11.jpg) | Airbus A320 | обычный | civilian | civilian | military |
| [13](../../data/images/aircraft-13.jpg) | ATR 72-600 | обычный | civilian | civilian | military |
| [15](../../data/images/aircraft-15.jpg) | Boeing 767-300F | сложный | civilian | civilian | military |
| [17](../../data/images/aircraft-17.jpg) | Airbus A330-200 | сложный | civilian | civilian | military |
| [18](../../data/images/aircraft-18.jpg) | Airbus A330 MRTT Voyager | сложный | military | civilian | military |
| [19](../../data/images/aircraft-19.jpg) | Boeing 737-800 | сложный | civilian | civilian | military |
| [21](../../data/images/aircraft-21.jpg) | Lockheed L-100-30 Hercules | сложный | civilian | civilian | military |
| [23](../../data/images/aircraft-23.jpg) | Beechcraft 200 Super King Air | сложный | civilian | civilian | military |
| [25](../../data/images/aircraft-25.jpg) | Canadair CL-415 | сложный | civilian | military | military |
| [26](../../data/images/aircraft-26.jpg) | Gulfstream C-37A | сложный | military | civilian | military |
| [27](../../data/images/aircraft-27.jpg) | Gulfstream V | сложный | civilian | civilian | military |
| [28](../../data/images/aircraft-28.jpg) | Boeing C-32A | сложный | military | civilian | military |
| [29](../../data/images/aircraft-29.jpg) | Boeing 757-200 | сложный | civilian | civilian | military |

Полные ответы моделей — [qwen.jsonl](qwen.jsonl), [smol.jsonl](smol.jsonl).
