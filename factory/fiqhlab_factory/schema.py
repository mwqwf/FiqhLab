"""التحقق من الكيانات على مخطط v1 (M1.1) بالمكتبة القياسية وحدها.

يدعم الجزء المستعمل من JSON Schema فقط: type · required · properties · additionalProperties ·
items · enum · const · pattern · minLength · minimum · oneOf · $ref داخلي.
"""
from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path

SCHEMA_PATH = Path(__file__).resolve().parents[1] / "schema" / "fiqhlab.schema.json"
_TYPES = {
    "object": dict, "array": list, "string": str, "boolean": bool,
    "integer": int, "number": (int, float),
}


@lru_cache(maxsize=1)
def load_schema() -> dict:
    return json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))


def entity_names() -> list[str]:
    return sorted(load_schema()["$defs"])


def _check(value, node: dict, path: str, root: dict) -> list[str]:
    if "$ref" in node:
        return _check(value, root["$defs"][node["$ref"].rsplit("/", 1)[1]], path, root)
    if "oneOf" in node:
        passing = [s for s in node["oneOf"] if not _check(value, s, path, root)]
        return [] if len(passing) == 1 else [f"{path}: يطابق {len(passing)} من صيغ oneOf والمطلوب واحدة"]
    errors: list[str] = []
    t = node.get("type")
    if t:
        py = _TYPES[t]
        if isinstance(value, bool) and t in ("integer", "number") or not isinstance(value, py):
            return [f"{path}: النوع {type(value).__name__} والمطلوب {t}"]
    if "const" in node and value != node["const"]:
        errors.append(f"{path}: القيمة يجب أن تكون {node['const']!r}")
    if "enum" in node and value not in node["enum"]:
        errors.append(f"{path}: {value!r} ليست من {node['enum']}")
    if isinstance(value, str):
        if len(value) < node.get("minLength", 0):
            errors.append(f"{path}: نص فارغ")
        if "pattern" in node and not re.search(node["pattern"], value):
            errors.append(f"{path}: {value!r} لا يطابق {node['pattern']}")
    if isinstance(value, (int, float)) and "minimum" in node and value < node["minimum"]:
        errors.append(f"{path}: أصغر من {node['minimum']}")
    # minItems: قيدٌ مكتوبٌ لا يُطبَّق ليس قيداً — ومنه «موضعٌ بلا مسار» (INV-01)
    if isinstance(value, list) and len(value) < node.get("minItems", 0):
        errors.append(f"{path}: قائمة دون {node['minItems']} عنصراً")
    if isinstance(value, list) and "items" in node:
        for i, item in enumerate(value):
            errors += _check(item, node["items"], f"{path}[{i}]", root)
    if isinstance(value, dict):
        props = node.get("properties", {})
        errors += [f"{path}: الحقل الإلزامي {k} مفقود" for k in node.get("required", []) if k not in value]
        extra = node.get("additionalProperties", True)
        for k, v in value.items():
            if k in props:
                errors += _check(v, props[k], f"{path}.{k}", root)
            elif extra is False:
                errors.append(f"{path}: حقل غير معروف {k}")
            elif isinstance(extra, dict):
                errors += _check(v, extra, f"{path}.{k}", root)
    return errors


def validate(entity: str, value) -> list[str]:
    """يعيد قائمة الأخطاء (فارغة إن صحّ)."""
    root = load_schema()
    if entity not in root["$defs"]:
        return [f"كيان غير معروف: {entity}"]
    return _check(value, root["$defs"][entity], entity, root)
