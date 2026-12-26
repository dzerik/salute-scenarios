"""Write a copy or patch the original cloud document without flattening its steps."""

from __future__ import annotations

import json
from copy import deepcopy
from typing import Any

from .encoder import decode_scenario, encode_scenario
from .spec import IntentSpec, IntentTrigger

type Object = dict[str, Any]


class ScenarioEditError(ValueError):
    """The editor cannot describe this change without losing source data."""

    def __init__(self, path: str, reason: str) -> None:
        self.path = path
        super().__init__(f"{path} — {reason}")


def _same(left: Any, right: Any) -> bool:
    # JSON equality distinguishes false, 0, null and omitted keys recursively.
    return json.dumps(left, sort_keys=True) == json.dumps(right, sort_keys=True)


def _patch(raw: Any, old: Any, new: Any, path: str) -> Any:
    """Apply only the changes between two editable projections to the original."""
    if _same(old, new):
        return deepcopy(raw)
    if isinstance(old, dict) and isinstance(new, dict) and isinstance(raw, dict):
        result = deepcopy(raw)
        for key in old.keys() - new.keys():
            result.pop(key, None)
        for key, value in new.items():
            if key not in old:
                result[key] = deepcopy(value)
            elif not _same(old[key], value):
                result[key] = _patch(raw.get(key), old[key], value, f"{path}.{key}")
        return result
    if isinstance(old, list) and isinstance(new, list) and isinstance(raw, list):
        if path.endswith(".conditions") and len(raw) == len(old):
            # Keep full source fragments when identical schedules move or are removed.
            free = list(range(len(old)))
            out = []
            for i, item in enumerate(new):
                j = next((k for k in free if _same(item, old[k])), None)
                if j is not None:
                    free.remove(j)
                    out.append(deepcopy(raw[j]))
                elif i in free and len(old) == len(new):
                    free.remove(i)
                    out.append(_patch(raw[i], old[i], item, f"{path}[{i}]"))
                else:
                    out.append(deepcopy(item))
            return out
        if len(raw) == len(old) == len(new):
            return [
                _patch(r, o, n, f"{path}[{i}]")
                for i, (r, o, n) in enumerate(zip(raw, old, new, strict=True))
            ]
        # REGIME and composite conditions carry their original children, including
        # opaque fields. A lossy list (e.g. desired_state) cannot be re-indexed.
        if not _same(raw, old) and path.endswith(".desired_state"):
            raise ScenarioEditError(path, "неоднозначная замена списка параметров")
    if path.endswith(".mode") and raw is not None and not _same(raw, old):
        raise ScenarioEditError(path, "неизвестный режим команды")
    return deepcopy(new)


def _tasks(
    raw: list[Object],
    previous: IntentSpec,
    old: list[Object],
    new: list[Object],
) -> list[Object]:
    path = "steps[0].tasks"
    if len(raw) != len(old):
        raise ScenarioEditError(path, "действие нельзя представить без потери данных")
    # Reserve exact matches first, so a reordered or deleted neighbour keeps its metadata.
    free = list(range(len(old)))
    matches = {}
    for i, task in enumerate(new):
        for j in free:
            if _same(task, old[j]):
                matches[i] = j
                free.remove(j)
                break
    result = []
    for i, task in enumerate(new):
        if i in matches:
            result.append(deepcopy(raw[matches[i]]))
            continue
        candidates = [j for j in free if old[j]["type"] == task["type"]]
        location = f"{path}[{i}]"
        if not candidates:
            result.append(deepcopy(task))
            continue
        if len(candidates) > 1 and (len(old) != len(new) or i not in candidates):
            raise ScenarioEditError(location, "неоднозначная перестановка действий")
        index = i if i in candidates else candidates[0]
        if previous.actions[index].unknown:
            raise ScenarioEditError(location, "неизвестное действие доступно только для чтения")
        free.remove(index)
        original = raw[index]
        # The REGIME encoder already tracks individual command identities on reorder.
        if task["type"] == "REGIME_COMMAND":
            result.append(deepcopy(task))
        else:
            result.append(_patch(original, old[index], task, location))
    for j in free:
        if previous.actions[j].unknown:
            raise ScenarioEditError(f"{path}[{j}]", "неизвестное действие потеряно")
    return result


def _conditions(raw: Object, old: Object, new: Object) -> Object:
    path = "steps[0].condition"
    before = old["nested_conditions_data"]["conditions"]
    after = new["nested_conditions_data"]["conditions"]
    nested = raw.get("nested_conditions_data")
    if not isinstance(nested, dict) or nested.get("relation") != "OR":
        if len(before) == len(after) == 1:
            return dict(_patch(raw, before[0], after[0], path))
        return new
    children = nested.get("conditions")
    if not isinstance(children, list) or len(before) != len(children):
        raise ScenarioEditError(path, "неоднозначная структура условий")
    # The form represents PHRASES separately, the wire order can be arbitrary.
    result = deepcopy(raw)
    for i, child in enumerate(children):
        if child.get("type") == "PHRASES":
            before.insert(i, before.pop())
            if after and after[-1].get("type") == "PHRASES":
                after.insert(i, after.pop())
            break
    result["nested_conditions_data"]["conditions"] = _patch(
        children, before, after, path + ".conditions"
    )
    return result


def _opaque(triggers: list[IntentTrigger]) -> list[Object]:
    result = []
    for trigger in triggers:
        if trigger.unknown:
            result.append(trigger.to_dict())
        elif trigger.type == "group":
            children = trigger.data.get("conditions", [])
            result.extend(_opaque([IntentTrigger.from_dict(item) for item in children]))
    return result


def _validate_projection(spec: IntentSpec, step: Object) -> None:
    if len(step["tasks"]) != sum(a.type != "ha_event_only" for a in spec.actions):
        raise ScenarioEditError("steps[0].tasks", "действие не может быть записано")
    children = step["condition"]["nested_conditions_data"]["conditions"]
    if len(children) != len(spec.triggers) + bool(spec.phrases):
        raise ScenarioEditError("steps[0].condition", "условие не может быть записано")


def _prepare(spec: IntentSpec) -> Object:
    if spec.original is None:
        fresh = deepcopy(encode_scenario(spec))
        _validate_projection(spec, fresh["steps"][0])
        return fresh
    source = deepcopy(spec.original)
    baseline = decode_scenario(source)
    edited = deepcopy(spec)
    edited.raw_extras = {**baseline.raw_extras, **edited.raw_extras}
    if not _same(_opaque(baseline.triggers), _opaque(edited.triggers)):
        raise ScenarioEditError("steps[0].condition", "неизвестное условие изменено")
    old = encode_scenario(baseline)
    new = encode_scenario(edited)
    old_step = old.pop("steps")[0]
    new_step = new.pop("steps")[0]
    source = dict(_patch(source, old, new, "scenario"))
    if not _same(baseline.to_dict(), edited.to_dict()):
        _validate_projection(edited, new_step)
    if not _same(old_step, new_step):
        steps = source.get("steps")
        if not isinstance(steps, list) or len(steps) != 1 or not isinstance(steps[0], dict):
            raise ScenarioEditError("steps", "редактор не может объединить несколько шагов")
        step = steps[0]
        if not _same(old_step["tasks"], new_step["tasks"]):
            step["tasks"] = _tasks(
                step.get("tasks") or [], baseline, old_step["tasks"], new_step["tasks"]
            )
        if not _same(old_step["condition"], new_step["condition"]):
            step["condition"] = _conditions(
                step.get("condition") or {}, old_step["condition"], new_step["condition"]
            )
    return source


def prepare_create(spec: IntentSpec) -> Object:
    """New scenarios never inherit the source scenario's identity or account metadata."""
    body = _prepare(spec)
    for key in ("id", "account_id", "meta", "is_faulty", "access_level"):
        body.pop(key, None)
    return body


def prepare_update(spec: IntentSpec, scenario_id: str | None = None) -> Object:
    """The ID in the path, the editable model and the original must agree."""
    original_id = (spec.original or {}).get("id")
    target = scenario_id or spec.id or original_id
    if not target or any(value and value != target for value in (spec.id, original_id)):
        raise ScenarioEditError("id", "нужен идентификатор исходного сценария")
    return {**_prepare(spec), "id": target}
