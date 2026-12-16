

# MyGym — сборка и запуск

Краткое руководство по настройке окружения, сборке десктопной версии через Nuitka и Android-приложения через Buildozer.

---

## 1. Виртуальное окружение

Создание и активация:

```bash
python3 -m venv .gymvenv
# Если нужна конкретная версия Python:
python3.12 -m venv .gymvenv

source .gymvenv/bin/activate
deactivate
```

---

## 2. Подготовка к сборке под Android

> Buildozer работает **только в Linux**. На Windows проще всего поставить WSL2 с Ubuntu.

### 2.1. Python-пакеты

```bash
pip install kivy xlwt==1.3.0
pip install buildozer
pip install python-for-android
```

- **Kivy** — фреймворк для интерфейса и логики приложения.
- **Buildozer** — автоматически скачивает Android SDK/NDK и собирает APK.
- **python-for-android** — сборщик, который использует Buildozer.

### 2.2. Системные зависимости

```bash
sudo apt install -y openjdk-17-jdk zlib1g-dev libffi-dev libssl-dev
```

---

## 3. Сборка под Android (Buildozer)

Базовый процесс:

1.  Напишите приложение на Kivy (обычно `main.py`).
2.  В каталоге проекта выполните:
    ```bash
    buildozer init
    ```
    Это создаст файл конфигурации `buildozer.spec`.
3.  Отредактируйте `buildozer.spec`: укажите название приложения, имя пакета, зависимости (`requirements = python3,kivy`) и прочее.
4.  Запустите сборку:
    ```bash
    buildozer -v android debug
    ```
    Первая сборка долгая — автоматически скачиваются SDK, NDK и другие инструменты. Готовый debug-APK появится в папке `bin/`.
5.  Очистка кэша сборки:
    ```bash
    buildozer android clean
    ```
6.  Полный сброс кэша:
    ```bash
     buildozer appclean
    ```

### 3.1. Отладка на телефоне

1.  Подключите телефон по USB.
2.  Включите режим разработчика и **«Отладка по USB»**:
    - Обычно: «Настройки» → «Для разработчиков» → «Отладка по USB».
    - Для конкретной ОС/прошивки уточняйте отдельно (например, у Xiaomi/HyperOS путь может отличаться).
3.  Запись логов в файл (из активированного venv):
    ```bash
    buildozer android logcat > android_log.txt
    ```
    В файле ищите строки с `Traceback` или `FATAL` — там будет причина ошибки.

---

## 4. Сборка десктопной версии (Nuitka)

### 4.1. Установка

Установите зависимости в окружение, из которого запускаете Nuitka.

```bash
source .gymvenv/bin/activate
python -m pip install kivy==2.3.2 xlwt==1.3.0 nuitka
python -c "import xlwt"
sudo apt install patchelf
```

Nuitka включает `xlwt` по настройке в `main.py`. Если старый бинарник выдаёт `No module named 'xlwt'`, пересоберите его после установки зависимостей.

### 4.2. Компиляция для тестирования (`standalone`)

```bash
python -m nuitka --mode=standalone \
  --product-name=MyGym --product-version=0.10 \
  --company-name=Vanhohenheim \
  --linux-create-installer main.py
```

Запуск после сборки:

```bash
cd main.dist
./main.bin
```

### 4.3. Компиляция в продакшен (`onefile`)

```bash
python -m nuitka --mode=onefile \
  --product-name=MyGym --product-version=0.10 \
  --company-name=Vanhohenheim \
  --output-filename=main main.py
```

Запуск после сборки:

```bash
./main
```

> ⚠️ `--linux-create-installer` требует режима `standalone` (или `app-dist`), а не `onefile`. Для `onefile` установщик Nuitka не создаёт.

---

## 5. Шпаргалка

| Задача | Команда |
|---|---|
| Активировать окружение | `source .gymvenv/bin/activate` |
| Выйти из окружения | `deactivate` |
| Собрать debug-APK | `buildozer -v android debug` |
| Очистить кэш Buildozer | `buildozer android clean` |
| Писать logcat в файл | `buildozer android logcat > android_log.txt` |
| Собрать standalone (Nuitka) | `python -m nuitka --mode=standalone ... main.py` |
| Собрать onefile (Nuitka) | `python -m nuitka --mode=onefile ... main.py` |

# Запуск скрипта без компиляции
KIVY_HOME=/tmp/kivy-home python main.py

В разделе «Сетка» кнопка «Экспорт всех записей XLS» сохраняет полную историю тренировок. На Android папка выбирается в системном диалоге сохранения.
