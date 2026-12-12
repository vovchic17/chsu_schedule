# Сборка и выпуск

## Документация

В корне репозитория запустите предпросмотр обеих языковых версий.

```bash
uv run --no-project --python 3.13 --with-requirements requirements-docs.txt python scripts/build_docs.py --open
```

Команда открывает двуязычный сайт на [порту 8000](http://127.0.0.1:8000/)
и выводит его адрес в терминал. Ссылка «Русский» в шапке английской версии
открывает соответствующую страницу с префиксом `/ru/`. После правок
перезапустите предпросмотр для повторной сборки.

Если зависимости установлены из `requirements-docs.txt`, команда
`python scripts/build_docs.py` собирает обе версии в `site/` и проверяет
ссылки. С параметром `--serve` можно открыть выведенный адрес вручную.
Передайте `--port 0`, чтобы автоматически выбрать свободный порт.

Английские страницы лежат в `docs/`, русские — в `docs/ru/`. Сохраняйте
одинаковые имена файлов в обеих версиях, чтобы переключатель находил перевод
текущей страницы. Шаблоны в `overrides/` и стили в `docs/stylesheets/chsu.css`
используются в обеих сборках.

Справочник API генерирует mkdocstrings. Английские докстринги хранятся в
исходниках Python, их русские переводы — в `scripts/docstrings.ru.toml`.
Ключ перевода совпадает с полным именем Python-объекта. При правке докстринга
из справочника API обновляйте перевод. Сохраняйте имена параметров и разделы
Google (`Args`, `Returns`, `Raises`, `Attributes`).

Красный цвет заголовков и основных кнопок взят из опубликованной палитры
университета. Файл логотипа взят с учебного портала ЧГУ.
[Брендбук ЧГУ, 2015](https://www.chsu.ru/upload/documents/universitet/simvolika/%D0%A7%D0%93%D0%A3%20%28Brandbook%29_06.2015.pdf#page=6) · [Учебный портал ЧГУ](https://sdo.chsu.ru/)

Конфигурация `.readthedocs.yaml` публикует обе версии одним сайтом.
Подключите репозиторий в панели Read the Docs. После первой сборки укажите
адрес сайта в `project.urls.Documentation` и README.
[Сборка Zensical на Read the Docs](https://docs.readthedocs.com/platform/latest/intro/zensical.html)

## Локальные проверки

Установите библиотеку, зависимости документации и инструменты проверки в
одно окружение Python. Выполните команды из корня репозитория.

```bash
python -m pip install -e . -r requirements-docs.txt mypy ruff
ruff check .
ruff format --check .
mypy --strict .
```

## Пакет

Версия задаётся в `chsu_schedule/__meta__.py`. Перед выпуском обновите
`CHANGELOG.md` и проверьте оба архива.

```bash
python -m pip install build twine
python -m build
python -m twine check --strict dist/*
```

Для первой публикации создайте на PyPI ожидающего доверенного издателя
(Pending Trusted Publisher) со следующими параметрами.

| Параметр | Значение |
| --- | --- |
| PyPI project name | `chsu_schedule` |
| Owner | `vovchic17` |
| Repository name | `chsu_schedule` |
| Workflow name | `deploy.yml` |
| Environment name | `pypi` |

Настройте окружение `pypi` в GitHub, если оно ещё не создано. Workflow
аутентифицируется в PyPI через OpenID Connect.
[Настройка доверенного издателя PyPI](https://docs.pypi.org/trusted-publishers/adding-a-publisher/)

Тег должен соответствовать версии пакета. Для версии `0.0.1` выполните
следующее после фиксации и отправки подготовленного коммита.

```bash
git tag v0.0.1
git push origin v0.0.1
```

После отправки тега GitHub Actions проверит версию, соберёт и опубликует
оба архива в PyPI, затем создаст черновик GitHub Release.
