"""Cas partagés spec/tests/cas.json, sur les données du Bénin fabriquées.

Les mêmes cas tournent contre le moteur Rust (core/tests/cas.rs) : le binding
doit donner exactement les mêmes réponses.
"""
import json

import pytest

from conftest import RACINE

CAS = json.loads((RACINE / "spec" / "tests" / "cas.json").read_text(encoding="utf-8"))["cases"]


def codes(v):
    return {"codes": [u["code"] for u in v]}


def executer(a, call, args, options, expect):
    if call == "get":
        u = a.get(args[0])
        return None if u is None else {k: u[k] for k in ("name", "level", "parent")}
    if call == "children":
        return codes(a.children(args[0]))
    if call == "parent":
        return {"code": a.parent(args[0])["code"]}
    if call == "ancestors":
        return codes(a.ancestors(args[0]))
    if call == "breadcrumb":
        return a.breadcrumb(args[0])
    if call == "level":
        return {"count": len(a.level(*args))}
    if call == "contains":
        return a.contains(*args)
    if call == "locate":
        l = a.locate(*args)
        if l is None:
            return None
        return {"codes": {str(u["level"]): u["code"] for u in l["units"]},
                "nearest": l["nearest"]["unit"]["code"] if l["nearest"] else None}
    if call == "normalize":
        return a.normalize(args[0], options.get("level"))
    if call == "search":
        r = [h["code"] for h in a.search(args[0], options.get("level"), options.get("within"), limit=20)]
        if "first" in expect:
            return {"first": r[0] if r else None}
        return {"contains": [c for c in expect["contains"] if c in r]}
    if call == "match_hierarchy":
        m = a.match_hierarchy(args[0])
        return {k: m[k] for k in expect}
    raise NotImplementedError(call)


@pytest.mark.parametrize("cas", CAS, ids=[c["id"] for c in CAS])
def test_cas(bj, cas):
    obtenu = executer(bj, cas["call"], cas["args"], cas.get("options", {}), cas["expect"] or {})
    assert obtenu == cas["expect"]
