# Die-cut Contour Generator

Генератор векторных контуров реза (die-cut) из растровых макетов. На вход — PNG/JPG, на выход — PDF с замкнутыми векторными путями в spot-цвете **CutContour** (стандарт плоттерной резки).

## Возможности

- **Kiss-cut режим** — если у рисунка есть белая кайма по краю, контур строится по ней.
- **Silhouette режим** — если каймы нет, контур строится по силуэту с отступом наружу (по умолчанию 3 мм).
- **Несколько рисунков** на одном изображении → отдельный контур для каждого.
- **Гладкие линии** — Douglas–Peucker + Chaikin + B-spline.
- **Реальный размер в мм** — из метаданных DPI или через параметры CLI.

## Требования

- Python 3.10+
- Git
- Windows / macOS / Linux

## Установка

Клонируйте репозиторий и перейдите в его папку.

```bash
git clone https://github.com/make-smart-products/die-cut-control.git
cd die-cut-control
```

**Windows (PowerShell)**

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

**macOS и Linux**

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
```

## Запуск

Выполняйте команды из папки `die-cut-control`.

### Один файл

**Windows (PowerShell)**

```powershell
.\.venv\Scripts\python.exe generate_contour.py examples/usergroups.png -o out/usergroups_cut.pdf --preview out/usergroups_preview.png
```

**macOS и Linux**

```bash
.venv/bin/python generate_contour.py examples/usergroups.png -o out/usergroups_cut.pdf --preview out/usergroups_preview.png
```

### Все примеры из `examples/`

**Windows (PowerShell)**

```powershell
.\.venv\Scripts\python.exe run_examples.py
```

**macOS и Linux**

```bash
.venv/bin/python run_examples.py
```

В папке `out/` появятся два файла для каждого примера.
- `*_cut.pdf` — векторный PDF с CutContour
- `*_preview.png` — PNG с наложенным контуром для визуальной проверки

## Параметры CLI

| Параметр | Описание |
|----------|----------|
| `input` | Входной PNG/JPG |
| `-o`, `--output` | Путь к выходному PDF |
| `--preview` | PNG-превью с контуром |
| `--width-mm` | Ширина в мм (переопределяет метаданные) |
| `--height-mm` | Высота в мм |
| `--dpi` | Fallback DPI, если в файле нет метаданных (default: 300) |
| `--offset-mm` | Отступ для silhouette-режима (default: 3) |
| `--min-area-ratio` | Мин. площадь рисунка как доля от кадра (default: 0.001) |
| `--kiss-cut-min-coverage` | Порог белой каймы для kiss-cut (default: 0.45) |

## Выходной PDF

- Размер страницы = физический размер изображения в мм.
- Каждый рисунок — отдельный замкнутый векторный path.
- Обводка: spot-цвет `CutContour` (CMYK 0/100/0/0), без заливки, hairline ~0.1 мм.
- PDF совместим с Illustrator, CorelDRAW и RIP плоттеров.

## Структура проекта

```
die-cut-control/
  die_cut/
    image_io.py      # загрузка, DPI → мм
    background.py    # оценка фона
    segment.py       # сегментация рисунков
    kiss_cut.py      # детекция белой каймы
    silhouette.py    # силуэт + offset
    smooth.py        # сглаживание
    pdf_export.py    # экспорт CutContour PDF
    preview.py       # превью-наложение
    pipeline.py      # основной пайплайн
  examples/          # тестовые макеты
  generate_contour.py
  run_examples.py
  requirements.txt
```

## Ограничения

Не поддерживается:
- фото наклеек на поверхности (блики, перспектива);
- белый рисунок на белом фоне без видимой каймы/тени.

## Проверка результата

1. Выполните команду из раздела «Все примеры».
2. Откройте `out/*_preview.png` — красный контур должен идти по кайме или снаружи силуэта (~3 мм).
3. Откройте `out/*_cut.pdf` в Illustrator — слой/объект с spot `CutContour` должен быть векторным.
