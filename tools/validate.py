"""Offline CV Profile 2.0 validator. SPDX-License-Identifier: 0BSD."""
import json
import math
import re
from decimal import Decimal
import sys
from pathlib import Path
from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = json.loads((ROOT / "schema/cv-profile-v2.schema.json").read_text(encoding="utf-8"))
Draft202012Validator.check_schema(SCHEMA)
STRUCTURE = Draft202012Validator(SCHEMA)
LIMIT = 25_000_000
MONTHS = "Январь Февраль Март Апрель Май Июнь Июль Август Сентябрь Октябрь Ноябрь Декабрь".split()


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def point(p):
    return (MONTHS[int(p["month"]) - 1] + " " if p["month"] else "") + str(int(p["year"]))


def label(period):
    a, b = period["start"], period["end"]
    if period["current"]:
        return point(a) + " — настоящее время"
    need(a["year"] < b["year"] or (a["year"] == b["year"] and
         (not a["month"] or not b["month"] or a["month"] <= b["month"])), "period-order")
    if a["year"] == b["year"] and not a["month"] and not b["month"]:
        return point(a)
    return point(a) + " — " + point(b).lower()


def validate(data):
    need(STRUCTURE.is_valid(data), "schema")
    p = data["profile"]
    ids, rows, available, variants = set(), set(), set(), set()

    def register(key):
        need(key not in ids, "duplicate-id")
        ids.add(key)

    for row in p["rows"]:
        key = row["uid"]
        register(key)
        rows.add(key)
        if "period" in row:
            need(label(row["period"]) == row["when"], "period-label")
        visible = not (row["private"] or row["check"])
        if visible and any(row[k].strip() for k in ("decision", "result")):
            available.add(key)
        for achievement in row["achievements"]:
            register(achievement["id"])
            if visible:
                available.add(achievement["id"])
    for variant in p["variants"]:
        register(variant["id"])
        variants.add(variant["id"])
        need(set(variant["picks"]) <= available, "unavailable-pick")
        if variant.get("order"):
            need(set(variant["order"]) == rows, "incomplete-order")
    need(p["activeVariant"] in variants, "active-variant")


def unique(pairs):
    result = {}
    for key, value in pairs:
        need(key not in result, "duplicate-key")
        result[key] = value
    return result


def safe_int(text):
    number = int(text)
    need(abs(number) <= 9007199254740991, "integer-range")
    return number


def finite(text):
    number = float(text)
    need(math.isfinite(number), "number")
    need(Decimal(text) == Decimal(str(number)), "numeric-precision")
    if number.is_integer():
        return safe_int(str(int(number)))
    return number


def check_export_size(data):
    profile = dict(data["profile"])
    for key in ("position", "contacts", "about", "education"):
        profile.setdefault(key, "")
    normalized = dict(data, profile=profile)
    out = json.dumps(normalized, ensure_ascii=False, indent=2, allow_nan=False)
    need(len(out.encode("utf-8")) <= LIMIT, "output-size")


def load(path):
    with path.open("rb") as stream:
        raw = stream.read(LIMIT + 1)
    need(len(raw) <= LIMIT, "size")
    data = json.loads(raw.decode("utf-8"), object_pairs_hook=unique,
                      parse_constant=finite, parse_float=finite, parse_int=safe_int)
    validate(data)
    check_export_size(data)
    return data


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit("Usage: python tools/validate.py FILE [FILE ...]")
    status = 0
    for i, filename in enumerate(sys.argv[1:], 1):
        try:
            load(Path(filename))
            print(i, "OK")
        except (ValueError, RecursionError, OSError, OverflowError) as error:
            reason = str(error) if type(error) is ValueError and re.fullmatch("[a-z-]+", str(error)) else "input"
            print(i, "INVALID", reason)
            status = 1
    sys.exit(status)
