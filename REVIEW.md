# Ревью черновика `show-removed-definitions`

Запрос: `review/request.md` — отчёт по удалению `get_flat_dependant` в FastAPI #16076 должен
показывать удалённую функцию, её файл/строку/фрагмент из `BASE`, прежнего вызывающего
`get_openapi_path` и коммит, из которого взят фрагмент.

## Замечания

1. **Неверный граф вызовов для удалённых определений.**
   `review/show-removed-definitions/design.md` («Resolve all callers against the `HEAD`
   graph»), `specs/removed-definitions/spec.md` (Requirement: Report removed definitions,
   «resolve their callers using the head snapshot») и `tasks.md` (1.2 «Look up callers in the
   current call graph») требуют искать вызывающих в `HEAD`.
   Сценарий: FastAPI #16076 (`87095aa...` → `7bcb78d...`), `get_flat_dependant` удалена, и
   вызов в `get_openapi_path` в `HEAD` уже заменён. В `HEAD`-графе вызывающего нет.
   Ожидаемый результат: для `removed`-узла использовать граф `BASE`; должен появиться
   `context`-узел `fastapi.openapi.utils.get_openapi_path` (`revision: "base"`, depth 1) и
   ребро `get_openapi_path → get_flat_dependant`.

2. **Неверный источник snippet для `BASE`-узлов.**
   `design.md` («Open all source snippets against `HEAD`»), `tasks.md` (2.2 «Load the selected
   source from the head snapshot») и `specs/removed-definitions/spec.md` (Requirement: Show
   source revisions) читают фрагмент из `HEAD`.
   Сценарий: удалённой `get_flat_dependant` в `HEAD` уже нет; файл и строка из `BASE` могут
   отсутствовать в `HEAD` или указывать на другой код.
   Ожидаемый результат: `removed`-узел и его `context`-вызывающие из `BASE` берут snippet из
   `BASE`; для удалённой функции snippet — строка определения `def get_flat_dependant(`
   (`line=147` в `BASE`). Узлы `HEAD` продолжают брать snippet из `HEAD`.

3. **В отчёте не зафиксирован коммит-источник узла.**
   `specs/removed-definitions/spec.md` требует только «label the source revision», но не
   отображение конкретного коммита.
   Сценарий: ревьюер выбирает удалённую функцию.
   Ожидаемый результат: HTML показывает ревизию (`base`/`head`) и полный хеш соответствующего
   коммита (`BASE` для `removed`/`BASE`-context, `HEAD` для `added`/`modified`/`HEAD`-context).

4. **Черновик не обновляет существующую возможность `impact-report`.**
   `proposal.md` оставляет `Modified Capabilities` пустым, хотя меняются контракт отчёта
   (появление `removed`-узлов и `BASE`-context), источник snippet и отображение ревизии.
   Ожидаемый результат: в `Modified Capabilities` указан `impact-report`, а change содержит
   `MODIFIED Requirements` для `impact-report`, сохраняя существующие заголовки и сценарии
   части 2.1.

5. **Задачи не покрывают проверку новых сценариев и регрессию части 2.1.**
   `tasks.md` ограничивается «verify the current report scenarios» и не проверяет граф `BASE`,
   snippet из `BASE`, отображение коммита и сохранение поведения `added`/`modified`.
   Ожидаемый результат: добавлены задачи на `BASE`-граф, snippet из ревизии узла, ревизию/хеш
   в HTML и прогон проверок части 2.1 вместе с регрессионным тестом.
