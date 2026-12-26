"""Editable scenarios, action parameters and form field descriptions.

The codec retains unrecognized top-level values in raw_extras. The document
editor also keeps the original tree to preserve unchanged nested fragments.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(slots=True)
class IntentAction:
    """Одно действие в intent'е.

    `type` — discriminator. Конкретный shape `data` определяется
    `intents.registry.ACTION_TYPES[type]`.

    Примеры:
        IntentAction(type="ha_event_only", data={})
        IntentAction(type="tts", data={"phrase": "...", "device_ids": [...]})
        IntentAction(type="device_command", data={
            "device_id": "...",
            "attributes": [{"key": "on_off", "type": "BOOL", "bool_value": True}],
        })

    `unknown` — флаг от encoder'а: action имеет тип не из registry
    (например неизвестный вариант `REGIME_COMMAND`). UI показывает его read-only,
    save сохраняет через `data["raw"]`.
    """

    type: str
    data: dict[str, Any] = field(default_factory=dict)
    unknown: bool = False

    def to_dict(self) -> dict[str, Any]:
        return {"type": self.type, "data": dict(self.data), "unknown": self.unknown}

    @classmethod
    def from_dict(cls, raw: dict[str, Any]) -> IntentAction:
        return cls(
            type=str(raw.get("type", "ha_event_only")),
            data=dict(raw.get("data") or {}),
            unknown=bool(raw.get("unknown", False)),
        )


@dataclass(slots=True)
class IntentTrigger:
    """Один триггер (условие запуска) в intent'е.

    Симметрично `IntentAction`. `type` — discriminator:
        'time'    — по расписанию (data={'rrule': ..., '_raw': исходный TIME});
                    _raw сохраняет execute_at, unknown fields и missing/null.
        'device'  — по состоянию устройства (data={'device_id', 'attribute',
                    'operator', 'delay_seconds', 'categories_slugs', 'parent_id'})
        'group' — дерево условий data={'relation': 'AND'|'OR', 'conditions': [...]}
        'check_device' — проверка состояния устройства, не событие запуска
        'check_scenario' — проверка data={'scenario_id', 'status'}
        'unknown' — неподдерживаемый condition (geo_time, …);
                    дословный оригинал в data['raw'], round-trip lossless.

    Голосовые фразы (PHRASES) — НЕ триггер этого типа: они живут в
    `IntentSpec.phrases` плоским списком (историческая совместимость).
    `_build_condition(phrases, triggers)` собирает и то, и другое в один
    top-OR при encode.
    """

    type: str
    data: dict[str, Any] = field(default_factory=dict)
    unknown: bool = False

    def to_dict(self) -> dict[str, Any]:
        return {"type": self.type, "data": dict(self.data), "unknown": self.unknown}

    @classmethod
    def from_dict(cls, raw: dict[str, Any]) -> IntentTrigger:
        return cls(
            type=str(raw.get("type", "unknown")),
            data=dict(raw.get("data") or {}),
            unknown=bool(raw.get("unknown", False)),
        )


@dataclass(slots=True)
class IntentSpec:
    """A scenario with voice phrases, structured triggers and ordered actions.

    The codec sets is_ha_managed when it recognizes all actions. Applications
    can populate last_fired_at independently. Keep original when editing an
    existing scenario, since the form representation omits the source document.
    """

    id: str | None = None
    name: str = ""
    phrases: list[str] = field(default_factory=list)
    triggers: list[IntentTrigger] = field(default_factory=list)
    actions: list[IntentAction] = field(default_factory=list)
    enabled: bool = True
    description: str = ""
    last_fired_at: str | None = None
    is_ha_managed: bool = True
    home_id: str | None = None
    raw_extras: dict[str, Any] = field(default_factory=dict)
    original: dict[str, Any] | None = field(default=None, repr=False, compare=False)

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "phrases": list(self.phrases),
            "triggers": [t.to_dict() for t in self.triggers],
            "actions": [a.to_dict() for a in self.actions],
            "enabled": self.enabled,
            "description": self.description,
            "last_fired_at": self.last_fired_at,
            "is_ha_managed": self.is_ha_managed,
            "home_id": self.home_id,
        }

    @classmethod
    def from_dict(cls, raw: dict[str, Any]) -> IntentSpec:
        return cls(
            id=raw.get("id"),
            name=str(raw.get("name", "")),
            phrases=[str(p) for p in (raw.get("phrases") or []) if str(p).strip()],
            triggers=[IntentTrigger.from_dict(t) for t in (raw.get("triggers") or [])],
            actions=[IntentAction.from_dict(a) for a in (raw.get("actions") or [])],
            enabled=bool(raw.get("enabled", True)),
            description=str(raw.get("description", "")),
            last_fired_at=raw.get("last_fired_at"),
            is_ha_managed=bool(raw.get("is_ha_managed", True)),
            home_id=raw.get("home_id"),
            raw_extras=dict(raw.get("raw_extras") or {}),
        )


# ---------------------------------------------------------------------------
# UI form schema — schema-driven dynamic field rendering
# ---------------------------------------------------------------------------


# Applications select a renderer by field type and handle template evaluation.
FieldType = str


@dataclass(slots=True, frozen=True)
class FieldSpec:
    """Одно поле в форме action data.

    Используется UI'ем для динамической генерации формы. Добавили
    новое action_type с новым полем — никаких изменений в JS не
    нужно, если тип поля уже среди известных рендереров. Нужен
    новый тип (slider, color_picker и т.п.) — добавляется один
    рендерер на фронте, FieldSpec'ы могут его сразу использовать.
    """

    key: str
    type: FieldType
    label: str
    required: bool = False
    multiple: bool = False
    default: Any = None
    options: tuple[str, ...] | None = None  # для type=enum
    help_text: str = ""
    # Hint для device_picker — показывать только устройства этих категорий.
    # None = все категории. Пример: ("sber_speaker",) для TTS-action'а.
    device_category: tuple[str, ...] | None = None

    def to_dict(self) -> dict[str, Any]:
        out: dict[str, Any] = {
            "key": self.key,
            "type": self.type,
            "label": self.label,
            "required": self.required,
            "multiple": self.multiple,
        }
        if self.default is not None:
            out["default"] = self.default
        if self.options is not None:
            out["options"] = list(self.options)
        if self.help_text:
            out["help_text"] = self.help_text
        if self.device_category is not None:
            out["device_category"] = list(self.device_category)
        return out


__all__ = ["FieldSpec", "FieldType", "IntentAction", "IntentSpec"]
