# repo-map

Индекс Python-репозитория на Tree-sitter: определения, imports, вызовы и пять запросов
к приближенному call graph.

## Запуск

```bash
uv sync
uv run repo-map --help
```

FastAPI для проверок клонируется рядом с репозиторием:

```text
work/
├── repo-map-starter/   этот репозиторий
└── fastapi/
    └── fastapi/        <- --root
```

## Запросы

Пример на FastAPI:

```bash
uv run repo-map definition fastapi.FastAPI --root ../fastapi/fastapi
```

```json
{
  "query": "definition",
  "input": "fastapi.FastAPI",
  "symbol": "fastapi.applications.FastAPI",
  "results": [
    {"qualified_name": "fastapi.applications.FastAPI", "kind": "class",
     "file": "fastapi/applications.py", "line": 42, "async": false}
  ]
}
```

Компактные примеры остальных запросов на fixture `tests/fixtures/tiny_pkg` (для FastAPI
используются те же команды с `--root ../fastapi/fastapi`):

```bash
uv run repo-map references tiny_pkg.b.helper --root tests/fixtures/tiny_pkg
```

```json
{
  "query": "references",
  "input": "tiny_pkg.b.helper",
  "symbol": "tiny_pkg.b.helper",
  "results": [
    {"kind": "import", "file": "tiny_pkg/a.py", "line": 4, "scope": "tiny_pkg.a"},
    {"kind": "call", "file": "tiny_pkg/a.py", "line": 8, "scope": "tiny_pkg.a.public_api"},
    {"kind": "call", "file": "tiny_pkg/b.py", "line": 11, "scope": "tiny_pkg.b.Formatter.format"}
  ]
}
```

```bash
uv run repo-map callers tiny_pkg.b.helper --root tests/fixtures/tiny_pkg
```

```json
{
  "query": "callers",
  "input": "tiny_pkg.b.helper",
  "symbol": "tiny_pkg.b.helper",
  "results": [
    {"qualified_name": "tiny_pkg.a.public_api", "kind": "function",
     "file": "tiny_pkg/a.py", "line": 7, "async": false},
    {"qualified_name": "tiny_pkg.b.Formatter.format", "kind": "method",
     "file": "tiny_pkg/b.py", "line": 10, "async": false}
  ]
}
```

```bash
uv run repo-map callees tiny_pkg.a.render --root tests/fixtures/tiny_pkg
```

```json
{
  "query": "callees",
  "input": "tiny_pkg.a.render",
  "symbol": "tiny_pkg.a.render",
  "results": [
    {"qualified_name": "tiny_pkg.b.Formatter", "kind": "class",
     "file": "tiny_pkg/b.py", "line": 9, "async": false}
  ],
  "external": [
    {"expression": "json.dumps", "target": "json.dumps",
     "file": "tiny_pkg/a.py", "line": 13}
  ],
  "unresolved": [
    {"expression": "formatter.format", "file": "tiny_pkg/a.py", "line": 13,
     "reason": "local variable"}
  ]
}
```

```bash
uv run repo-map path tiny_pkg.public_api tiny_pkg.b.normalize \
    --root tests/fixtures/tiny_pkg
```

```json
{
  "query": "path",
  "source": "tiny_pkg.a.public_api",
  "target": "tiny_pkg.b.normalize",
  "path": ["tiny_pkg.a.public_api", "tiny_pkg.b.helper", "tiny_pkg.b.normalize"]
}
```

`references` возвращает импорты (`kind: import`) и разрешенные вызовы (`kind: call`);
`callers` — определения вызывающих символов; `callees` делит вызовы на `results`
(внутри проекта), `external` и `unresolved`; `path` — кратчайший путь в графе или `null`.

## Формат JSON

Формат полностью соответствует условию: дополнительные поля не добавлялись.
Имена в ответе всегда canonical (по месту определения), даже если запрос использовал
alias или re-export. Причина unresolved (`reason`) — короткая строка: `local variable`,
`dynamic receiver`, `not defined in class`, `unknown name`, `module is not callable`,
`monkey patched`.

## Impact-отчёт

Команда `impact` сравнивает два коммита Git и показывает изменения определений пакета
вместе с вызывающими их функциями (глубина 1 и 2 по приближенному call graph):

```bash
uv run repo-map impact \
    --root ../fastapi/fastapi \
    --base 6ab68c62b86c5d222659a37cb2abbd4a52136a94 \
    --head 08dad5c69fbeac83616226b4d56b6c79b8683767 \
    --html /tmp/fastapi-impact.html
```

JSON печатается в stdout, а `--html` дополнительно сохраняет автономный офлайн-отчёт с
подписями статусов (`added`, `modified`, `removed`, `context`), переключателем глубины
1/2, выбором узла и его snippet. `BASE` и `HEAD` могут быть любыми Git-ревизиями; код
возврата `1` означает ошибку Git/записи HTML, `2` — неверные аргументы или путь `--root`.

Публичные проверки практического задания 2:

```bash
uv run pytest -q -rs checks/test_impact.py -k 'not removed'
```

## Проверки

```bash
uv run pytest -q
uv run pytest -q -m fastapi   # нужен ../fastapi
uv run ruff check .
uv run ruff format --check .
```

Свои тесты лежат в `tests/test_rules.py`, `tests/test_fix_queries.py` и
`tests/test_impact_report.py`; fixture `tests/fixtures/rules_pkg/` покрывает обязательные
правила разрешения имен и случаи, которые должны остаться unresolved.
`tests/fixtures/ns_pkg/` проверяет импорты в пакете без `__init__.py`.
