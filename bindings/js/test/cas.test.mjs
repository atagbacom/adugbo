// Cas partagés spec/tests/cas.json sur le Bénin : mêmes réponses que Rust et Python.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { test } from "node:test";

import { Adugbo } from "../core/index.js";
import { BJ, BJ_PRESENT, paquet, RACINE } from "./outils.mjs";

const CAS = JSON.parse(readFileSync(join(RACINE, "spec/tests/cas.json"), "utf8")).cases;
const a = BJ_PRESENT ? await Adugbo.create(paquet(BJ)) : null;
const codes = (v) => ({ codes: v.map((u) => u.code) });

function executer(call, args, options, expect) {
  switch (call) {
    case "get": {
      const u = a.get(args[0]);
      return u && { name: u.name, level: u.level, parent: u.parent };
    }
    case "children": return codes(a.children(args[0]));
    case "parent": return { code: a.parent(args[0]).code };
    case "ancestors": return codes(a.ancestors(args[0]));
    case "breadcrumb": return a.breadcrumb(args[0]);
    case "level": return { count: a.level(...args).length };
    case "contains": return a.contains(...args);
    case "locate": {
      const l = a.locate(...args);
      return l && {
        codes: Object.fromEntries(l.units.map((u) => [String(u.level), u.code])),
        nearest: l.nearest?.unit.code ?? null,
      };
    }
    case "normalize": return a.normalize(args[0], options);
    case "search": {
      const r = a.search(args[0], { ...options, limit: 20 }).map((h) => h.code);
      return "first" in expect ? { first: r[0] ?? null } : { contains: expect.contains.filter((c) => r.includes(c)) };
    }
    case "match_hierarchy": {
      const m = a.matchHierarchy(args[0]);
      return Object.fromEntries(Object.keys(expect).map((k) => [k, m[k]]));
    }
    default: throw new Error(`appel non pris en charge : ${call}`);
  }
}

for (const c of CAS) {
  test(c.id, { skip: !BJ_PRESENT && "données du Bénin non fabriquées (make donnees)" }, () => {
    assert.deepEqual(executer(c.call, c.args, c.options ?? {}, c.expect ?? {}), c.expect);
  });
}
