# salute-scenarios

Чтение и редактирование сценариев Салюта с сохранением неизвестных данных. Пользователи библиотеки — SberHome и редактор автоматизаций SberStack.

Различайте документ чтения, создание и обновление. Сохраняйте смысл неизменённых действий.

Проект 3 из 7 в плане выделения библиотек. Пока подготовлены структура пакета
`salute_scenarios`, проверка установки и предложение OpenSpec. Реализация запланирована.

## План работ

- [Цель и границы](openspec/changes/extract-scenario-editor/proposal.md)
- [Устройство библиотеки и переход](openspec/changes/extract-scenario-editor/design.md)
- [Требования и сценарии](openspec/changes/extract-scenario-editor/specs/)
- [Задачи и критерии завершения](openspec/changes/extract-scenario-editor/tasks.md)

## Локальная проверка

Для разработки используем Python 3.13 и uv. Нижняя граница Python 3.13
запланирована для совместимости с потребителями. Для OpenSpec нужны Node.js
и npm. Запускайте команды из корня проекта.

```bash
uv sync --locked --python 3.13
uv run --locked pytest
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked mypy
./scripts/openspec.sh status --change extract-scenario-editor
./scripts/openspec.sh validate --all --strict
```

Во время работы отмечайте в `tasks.md` только проверенные задачи. После
переноса и проверки совместимости архивируйте изменение через OpenSpec.
