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
вместе с вызывающими их функциями (глубина 1 и 2 по приближенному call graph).

Отчёт для публичной проверки PR #14463 (`get_openapi_path`):

```bash
uv run repo-map impact \
    --root ../fastapi/fastapi \
    --base 6ab68c62b86c5d222659a37cb2abbd4a52136a94 \
    --head 08dad5c69fbeac83616226b4d56b6c79b8683767 \
    --html /tmp/fastapi-14463-impact.html
```

Отчёт для публичной проверки PR #16076 (удалённая `get_flat_dependant`):

```bash
uv run repo-map impact \
    --root ../fastapi/fastapi \
    --base 87095aa581bdd0439c68ac0ec8744f1cb6e0b8df \
    --head 7bcb78d10d818b05791a34b41d6e84f0e8871013 \
    --html /tmp/fastapi-16076-impact.html
```

JSON печатается в stdout, а `--html` дополнительно сохраняет автономный офлайн-отчёт с
подписями статусов (`added`, `modified`, `removed`, `context`), переключателем глубины
1/2, выбором узла и его snippet. `BASE` и `HEAD` могут быть любыми Git-ревизиями; код
возврата `1` означает ошибку Git/записи HTML, `2` — неверные аргументы или путь `--root`.

Публичные проверки практического задания 2:

```bash
# часть 2.1: отчёт без removed-узлов
uv run pytest -q -rs checks/test_impact.py -k 'not removed'
# часть 2.2: отчёт с removed-узлами и BASE-контекстом
uv run pytest -q -rs checks/test_impact.py -k 'not part1'
```

### Свой PR для защиты

Взят слитый PR FastAPI
[#16071 «Avoid flattening dependencies for body fields»](https://github.com/fastapi/fastapi/pull/16071).
Он меняет определения в двух Python-файлах пакета: `fastapi/dependencies/utils.py` и
`fastapi/routing.py`.

- `BASE`: `7ac0f1b541b8df5921b45486a5c72a49965d00af`
- `HEAD`: `23e4a10434cf61438c4508d94404680bdcd8bf59`

Команда генерации отчёта (из корня этого репозитория при клоне FastAPI в `../fastapi`):

```bash
uv run repo-map impact \
    --root ../fastapi/fastapi \
    --base 7ac0f1b541b8df5921b45486a5c72a49965d00af \
    --head 23e4a10434cf61438c4508d94404680bdcd8bf59 \
    --html /tmp/fastapi-16071-impact.html
```

Найденные связи в отчёте:

- `BASE`: `fastapi.routing._populate_api_route_state` (depth 1, `context`) вызывает
  удалённую `fastapi.dependencies.utils.get_body_field` (depth 0, `removed`); над ней
  `fastapi.routing.APIRoute.__init__` и
  `fastapi.routing._EffectiveRouteContext.from_api_route` (depth 2, `context`).
- `HEAD`: `fastapi.routing.APIRoute.__init__` (depth 1, `context`) вызывает
  `fastapi.routing._populate_api_route_state`, которая вызывает изменённую
  `fastapi.dependencies.utils._get_body_field`; `_populate_api_route_state` также вызывает
  `fastapi.routing._build_dependant_with_parameterless_dependencies` (depth 1, `context`).

Что проверить в отчёте: `fastapi/routing.py` и `fastapi/dependencies/utils.py` присутствуют
в узлах, есть `removed`-узел `get_body_field` с snippet из `BASE` (`def get_body_field(`,
строка 1046) и `context`-узлы глубины 1/2; рёбра не смешивают ревизии; в HTML при выборе
узла видны статус, файл, строка определения, snippet и полный хеш коммита (`BASE` или
`HEAD`), а переключатели глубины 1/2 скрывают лишние уровни.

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
