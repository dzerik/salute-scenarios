# salute-scenarios

Редактор сценариев Салюта для Python 3.13+. Дистрибутив 0.2.0 использует
стандартную библиотеку. Для календарных правил нужна системная база часовых поясов.
Запросы к серверу, YAML и шаблоны остаются у вызывающей стороны.

## Чтение и запись

```python
from salute_scenarios import decode_scenario, prepare_create, prepare_update

draft = decode_scenario(document)
draft.name = "Вечер дома"
update = prepare_update(draft)
copy = prepare_create(draft)
```

`decode_scenario` сохраняет независимую копию исходного документа в
`IntentSpec.original`. `to_dict()` отдаёт поля формы. При обратном преобразовании
из формы восстановите `original` на сервере из исходного сценария.
Для построения формы используйте `schema_dict()`.

`prepare_update` сверяет идентификаторы, переносит только изменённые
параметры на исходный документ и сохраняет неизвестные поля. `prepare_create`
опускает ID, сведения аккаунта, метаданные записи, признак ошибки и уровень
доступа исходного сценария. Копирование сохраняет ссылки на устройства и
другие сценарии. `encode_scenario` формирует обычное представление модели,
его используют для новых действий и сравнения доступных полей.

Если редактор не может определить нужный шаг, распознать режим или
без потерь заменить список параметров, `ScenarioEditError.path` указывает
на проблемный фрагмент. Для несовместимых расписаний сохраняются исключения
`ScheduleError` и `ReadOnlyScheduleError`. Все проверки выполняются локально.
Тестовый документ с восемью действиями находится в `tests/fixtures/`.

## Сборка и обновление HACS

Выполните из корня библиотеки. Вторая команда синхронизации проверяет
содержимое поставки без записи файлов.

```bash
uv sync --locked
uv run --locked pytest
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked mypy
uv build --wheel
uv run python scripts/sync_integration.py dist/salute_scenarios-0.2.0-py3-none-any.whl ../ha-sberhome
uv run python scripts/sync_integration.py dist/salute_scenarios-0.2.0-py3-none-any.whl ../ha-sberhome --check
./scripts/openspec.sh validate --all --strict
```

Спецификации находятся в [OpenSpec](openspec/).
