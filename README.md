# salute-scenarios

[![CI](https://github.com/dzerik/salute-scenarios/actions/workflows/ci.yml/badge.svg)](https://github.com/dzerik/salute-scenarios/actions/workflows/ci.yml)
[![Security](https://github.com/dzerik/salute-scenarios/actions/workflows/security.yml/badge.svg)](https://github.com/dzerik/salute-scenarios/actions/workflows/security.yml)
[![PyPI](https://img.shields.io/pypi/v/salute-scenarios)](https://pypi.org/project/salute-scenarios/)

Read and edit Sber Smart Home scenarios in Python. Rename a scenario, change
a voice phrase or edit a device command while retaining fields your application
does not understand. The library works offline with ordinary Python dictionaries.
Your application handles authentication, transport and storage.

## Installation

Requires Python 3.13 or later. The package uses the standard library.

```bash
python -m pip install salute-scenarios
```

Calendar rules use the IANA time zone database. On systems without a local
database, install it with `python -m pip install tzdata`.

## Rename a scenario and prepare a copy

```python
from salute_scenarios import decode_scenario, prepare_create, prepare_update

document = {
    "id": "evening",
    "name": "Evening",
    "steps": [{"tasks": [{"type": "TRIGGER_NOTIFY_COMMAND", "extension": 7}]}],
}

draft = decode_scenario(document)
draft.name = "Movie night"
update = prepare_update(draft, scenario_id="evening")
duplicate = prepare_create(draft)

assert update == {**document, "name": "Movie night"}
assert "id" not in duplicate
assert document["name"] == "Evening"
```

`decode_scenario` stores a deep copy in `IntentSpec.original`. `prepare_update`
checks that the supplied ID, draft ID and original ID agree when present. It
applies edits to the source document. `prepare_create` removes the scenario ID,
account ID, metadata, access level and fault flag. Review device references and
home IDs before using a copy in another home.

## Create a voice trigger

```python
from salute_scenarios import IntentAction, IntentSpec, prepare_create

draft = IntentSpec(
    name="Notify",
    phrases=["Good morning"],
    actions=[IntentAction(type="trigger_notify")],
)
body = prepare_create(draft)
assert body["steps"][0]["tasks"] == [{"type": "TRIGGER_NOTIFY_COMMAND"}]
```

## Editing rules

- `IntentSpec` holds phrases, ordered actions and structured triggers. Use
  `IntentTrigger` for conditions such as a schedule or a check on another
  scenario. Nested groups retain their logical relations.
- `list_actions()` returns the registered codecs. `get_action(action_type)`
  returns a registration or `None`. `schema_dict()` returns form definitions.
  Built-in field labels and validation messages are in Russian.
- `draft.to_dict()` omits the original document. After `IntentSpec.from_dict(data)`,
  restore `draft.original` from a trusted copy before editing an existing
  scenario. Treat source documents and unknown fields as private.
- Keep unknown actions and conditions intact. A multi-step document can be
  renamed, but editing its tasks as a single step is ambiguous.
  `ScenarioEditError.path` identifies where an edit failed.
- Schedule validation can raise `ScheduleError` or `ReadOnlyScheduleError`
  from `salute_scenarios.schedules`. Leave unsupported rules unchanged.
- `encode_scenario(draft)` builds a document from the editable fields. Use
  `prepare_create` and `prepare_update` for validated writes that preserve
  source fragments. None of these functions sends a request.

## Project

Independent community project. Distributed under the MIT license.

[Changelog](https://github.com/dzerik/salute-scenarios/blob/main/CHANGELOG.md) ·
[Support](https://github.com/dzerik/salute-scenarios/blob/main/SUPPORT.md) ·
[Contributing](https://github.com/dzerik/salute-scenarios/blob/main/CONTRIBUTING.md) ·
[Code of conduct](https://github.com/dzerik/salute-scenarios/blob/main/CODE_OF_CONDUCT.md) ·
[Security](https://github.com/dzerik/salute-scenarios/security/policy) ·
[License](https://github.com/dzerik/salute-scenarios/blob/main/LICENSE) ·
[Legal notices](https://github.com/dzerik/salute-scenarios/blob/main/LEGAL.md)
