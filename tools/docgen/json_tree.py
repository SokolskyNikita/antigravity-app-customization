"""Nest flat per-key records ("models.list[].modelId") into a tree.

    from json_tree import nest
    tree = nest(rows)            # rows: dicts with a dotted "key"

Each record becomes a node holding its own fields. Child keys of an object go under "keys", and
the fields of list items under "items" -> "keys". Parents that have no record of their own are
created empty. Used for the files in docs/reference/data/settings/.
"""
import re


def _parts(key):
    """'models.list[].modelId' -> [('models', False), ('list', True), ('modelId', False)]."""
    out = []
    for part in re.findall(r"[^.\[\]]+(?:\[\])?", key):
        out.append((part[:-2], True) if part.endswith("[]") else (part, False))
    return out


def nest(rows, drop=("key",)):
    root = {}
    for row in rows:
        parts = _parts(row["key"])
        level = root
        for i, (name, is_list) in enumerate(parts):
            node = level.setdefault(name, {})
            if i == len(parts) - 1:
                fields = {k: v for k, v in row.items() if k not in drop}
                children = {k: node.pop(k) for k in ("keys", "items") if k in node}
                node.update(fields)
                node.update(children)
            if is_list:
                level = node.setdefault("items", {}).setdefault("keys", {})
            elif i < len(parts) - 1:
                level = node.setdefault("keys", {})
    return root


def flatten(tree, prefix=""):
    """The inverse: yield (dotted key, fields) for every node that has fields."""
    for name, node in tree.items():
        key = f"{prefix}{name}"
        fields = {k: v for k, v in node.items() if k not in ("keys", "items")}
        if fields:
            yield key, fields
        if "keys" in node:
            yield from flatten(node["keys"], key + ".")
        if "items" in node:
            yield from flatten(node["items"].get("keys", {}), key + "[].")
