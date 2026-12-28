"""Which gate-level group covers each row of README.md's protocol table.

README.md says every row of "Every post-hardware protocol" (175 rows) has a
scenario that passed on the submitted netlist with typical-corner cell
delays. This script joins the files that claim rests on:

- README.md's table: each row's programs (the backticked names in the
  Programs column);
- ``tools/tests/test_fw_*.py``: the test module(s) that load each program
  (a string literal naming ``firmware/<program>.loom`` or the bare program
  name), and, for each scenario body, the programs it reaches through the
  module's own helpers and constants (narrowed by the scenario's name when
  a shared helper names several programs, see :func:`narrow`);
- ``test/test_fw.py``: MODULES, the modules the gate-level run can select;
- ``scripts/gl/sdf_groups.txt``: each group's FW_MODULES and FILTER;
- ``docs/reviews/d037-gate7-results.txt`` and ``docs/reviews/d037-q-results.txt``:
  each group's PASS line and the scenarios that passed (in the q file only
  the current runs, not the superseded section at its end).

A row is covered at "program" level when a scenario that passed reaches one
of the row's programs, and at "module" level when the only scenario that
passed in the row's test module reaches other programs. It prints one
Markdown table and a final line with the counts, and exits 1 if a row is
not covered. Standard library only::

    python -m tools.gl_coverage            # the table
    python -m tools.gl_coverage --header   # with the two-line header of
                                           # docs/reviews/gl-coverage.md
"""

from __future__ import annotations

import argparse
import ast
import pathlib
import re
import sys
from dataclasses import dataclass, field

REPO = pathlib.Path(__file__).resolve().parents[1]
README = REPO / "README.md"
FIRMWARE = REPO / "firmware"
TESTS = REPO / "tools" / "tests"
TEST_FW = REPO / "test" / "test_fw.py"
GROUPS = REPO / "scripts" / "gl" / "sdf_groups.txt"
RESULTS = (REPO / "docs" / "reviews" / "d037-gate7-results.txt",
           REPO / "docs" / "reviews" / "d037-q-results.txt")
TABLE_HEADING = "## Every post-hardware protocol"
#: The q file keeps its superseded first runs after this line.
SUPERSEDED = "# Earlier runs"
RESULT_LINE = re.compile(r"^(\S+)\s+(PASS|FAIL)\s+(\S+)\s+scenarios\s+(\d+)\s+"
                         r"passed\s+(\d+)\s+failed\s+(\d+)\s+(.*)$")


@dataclass
class Row:
    family: str
    protocol: str
    programs: list[str]


@dataclass
class Group:
    tag: str
    module: str
    fw_modules: list[str]
    filter: str


@dataclass
class Result:
    tag: str
    result: str
    module: str
    scenarios: list[str]
    record: str
    line: int


@dataclass
class Cover:
    row: Row
    modules: list[str] = field(default_factory=list)
    #: ``(group tag, scenario, filter alternative, result, record, programs reached)``
    hits: list[tuple] = field(default_factory=list)
    level: str = "none"


def _rel(path: pathlib.Path) -> str:
    return path.relative_to(REPO).as_posix()


# ---------------------------------------------------------------- README table

def readme_rows(path: pathlib.Path = README) -> list[Row]:
    """The rows of README.md's "Every post-hardware protocol" table."""
    lines = path.read_text(encoding="utf-8").splitlines()
    start = lines.index(TABLE_HEADING)
    rows: list[Row] = []
    in_table = False
    for line in lines[start + 1:]:
        if line.startswith("| Family | Protocol"):
            in_table = True
            continue
        if not in_table:
            continue
        if not line.startswith("|"):
            break
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if not re.fullmatch(r"F\d+", cells[0]):
            continue
        rows.append(Row(cells[0], cells[1], re.findall(r"`([^`]+)`", cells[2])))
    return rows


# ---------------------------------------------------------------- test modules

def firmware_programs() -> set[str]:
    return {p.stem for p in FIRMWARE.glob("*.loom")}


def fw_modules_in_test_fw(path: pathlib.Path = TEST_FW) -> list[str]:
    """The module names in test/test_fw.py's MODULES tuple."""
    text = path.read_text(encoding="utf-8")
    m = re.search(r"^MODULES = \((.*?)\)\s*$", text, re.S | re.M)
    return re.findall(r"\b(test_fw_\w+)", m.group(1)) if m else []


class ModuleInfo:
    """One ``tools/tests/test_fw_*.py``: the programs it names, and for each
    test body the programs it reaches through module-level names."""

    def __init__(self, path: pathlib.Path, known: set[str]):
        self.name = path.stem
        self.tree = ast.parse(path.read_text(encoding="utf-8"))
        self.known = known
        self.defs: dict[str, list[ast.AST]] = {}
        for node in self.tree.body:
            for name in _defined(node):
                self.defs.setdefault(name, []).append(node)
        self.programs = self._literals(self.tree)
        self._memo: dict[str, set[str]] = {}

    def _literals(self, node: ast.AST) -> set[str]:
        """Programs named by a string literal in ``node`` that is exactly a
        program's name, ``<name>.loom`` or a path ending in it (docstrings,
        which are prose, are left out)."""
        docs = set()
        for sub in ast.walk(node):
            if isinstance(sub, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                body = sub.body
                if body and isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant):
                    docs.add(id(body[0].value))
        out = set()
        for sub in ast.walk(node):
            if (isinstance(sub, ast.Constant) and isinstance(sub.value, str)
                    and id(sub) not in docs):
                m = re.fullmatch(r"(?:.*/)?([a-z0-9_]+)(?:\.loom)?", sub.value.strip())
                if m and m.group(1) in self.known:
                    out.add(m.group(1))
        return out

    def reached(self, name: str) -> set[str]:
        """Programs named in ``name``'s definition or in any module-level
        name it uses, followed through the module."""
        if name in self._memo:
            return self._memo[name]
        seen, todo, progs = {name}, [name], set()
        while todo:
            n = todo.pop()
            for node in self.defs.get(n, []):
                progs |= self._literals(node)
                for sub in ast.walk(node):
                    if isinstance(sub, ast.Name) and sub.id in self.defs and sub.id not in seen:
                        seen.add(sub.id)
                        todo.append(sub.id)
        self._memo[name] = progs
        return progs

    def scenario_func(self, scenario: str) -> str | None:
        """The test function a cocotb test name comes from (the longest
        ``test_*`` name that is the scenario or a prefix of it followed by a
        parameter suffix)."""
        best = None
        for name in self.defs:
            if not name.startswith("test_"):
                continue
            if scenario == name or scenario.startswith(name + "_"):
                if best is None or len(name) > len(best):
                    best = name
        return best


def _defined(node: ast.AST) -> list[str]:
    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
        return [node.name]
    names = []
    if isinstance(node, (ast.Assign, ast.AnnAssign, ast.AugAssign)):
        targets = node.targets if isinstance(node, ast.Assign) else [node.target]
        for t in targets:
            for sub in ast.walk(t):
                if isinstance(sub, ast.Name):
                    names.append(sub.id)
    return names


def load_modules() -> dict[str, ModuleInfo]:
    known = firmware_programs()
    return {p.stem: ModuleInfo(p, known) for p in sorted(TESTS.glob("test_fw_*.py"))}


# ---------------------------------------------------------------- groups and results

def read_groups(path: pathlib.Path = GROUPS) -> dict[str, Group]:
    groups = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        tag, module, fw, filt = line.split("\t")
        groups[tag] = Group(tag, module, [] if fw == "-" else fw.split(","), filt)
    return groups


def read_results(paths=RESULTS) -> dict[str, list[Result]]:
    """Every current result line, by group tag (a group run twice has two)."""
    out: dict[str, list[Result]] = {}
    for path in paths:
        for i, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if line.startswith(SUPERSEDED):
                break
            m = RESULT_LINE.match(line)
            if not m:
                continue
            tag, result, module = m.group(1), m.group(2), m.group(3)
            rest = re.sub(r"\(again[^)]*\)", "", m.group(7))
            names = [w for w in rest.split() if w.startswith("test_")]
            ok = result == "PASS" and m.group(6) == "0" and m.group(4) == m.group(5)
            out.setdefault(tag, []).append(
                Result(tag, "PASS" if ok else "FAIL", module, names, _rel(path), i))
    return out


def filter_alternative(filt: str, scenario: str) -> str | None:
    """The alternative of a group's FILTER regex that matches ``scenario``
    (the whole filter if it has no top-level alternatives)."""
    body, end = filt, ""
    if body.endswith("$"):
        body, end = body[:-1], "$"
    if body.startswith("(") and body.endswith(")"):
        alts = body[1:-1].split("|")
    else:
        alts = [body]
    for alt in alts:
        if re.search(alt + end, scenario):
            return alt + end
    return None


#: Words of program names too common to tell programs apart.
COMMON = {"tx", "rx", "host", "pad", "device", "master", "slave", "node", "sender",
          "receiver", "reader", "controller", "tag", "gen", "dec", "enc", "client",
          "server", "the", "and", "together"}


def narrow(progs: set[str], scenario: str) -> set[str]:
    """When a shared helper makes a scenario reach several programs, keep
    the ones whose distinctive name words appear in the scenario's name
    (``test_snes_host_...`` keeps the SNES programs, not the Sega ones that
    the same helper table names). If no program's words appear, keep them
    all (``test_four_..._at_once`` runs every one it reaches)."""
    if len(progs) < 2:
        return progs
    words = set(scenario.split("_"))
    kept = {p for p in progs
            if any(w in words for w in p.split("_") if len(w) > 2 and w not in COMMON)}
    return kept or progs


# ---------------------------------------------------------------- the join

def coverage() -> tuple[list[Cover], dict]:
    rows = readme_rows()
    modules = load_modules()
    selectable = set(fw_modules_in_test_fw())
    groups = read_groups()
    results = read_results()

    # Every passing (group, scenario) with its module and the programs it reaches.
    passed = []  # (tag, module, scenario, alternative, record, programs)
    for tag, group in groups.items():
        for res in results.get(tag, []):
            if res.result != "PASS":
                continue
            for scen in res.scenarios:
                for mod in group.fw_modules:
                    info = modules.get(mod)
                    func = info.scenario_func(scen) if info else None
                    if func is None:
                        continue
                    passed.append((tag, mod, scen, filter_alternative(group.filter, scen),
                                   "%s:%d" % (res.record, res.line),
                                   narrow(info.reached(func), scen)))
                    break

    covers = []
    for row in rows:
        c = Cover(row)
        want = set(row.programs)
        c.modules = sorted(m for m, info in modules.items()
                           if m in selectable and info.programs & want)
        prog_hits = [p for p in passed if p[5] & want]
        if prog_hits:
            c.level = "program"
            c.hits = prog_hits
        else:
            mod_hits = [p for p in passed if p[1] in c.modules]
            if mod_hits:
                c.level = "module"
                c.hits = mod_hits
        covers.append(c)
    info = {"groups": len(groups), "results": sum(len(v) for v in results.values()),
            "passed_scenarios": len(passed)}
    return covers, info


def _cell(text: str) -> str:
    return text.replace("|", "\\|")


def _uniq(items) -> list:
    out = []
    for x in items:
        if x not in out:
            out.append(x)
    return out


def table(covers: list[Cover]) -> str:
    lines = ["| # | Row | Program(s) | Test module | Group(s) | Scenario filter | Coverage | Result | Record file |",
             "|---|---|---|---|---|---|---|---|---|"]
    for i, c in enumerate(covers, 1):
        progs = ", ".join("`%s`" % p for p in c.row.programs)
        if c.hits:
            mods = _uniq(h[1] for h in c.hits)
            tags = _uniq(h[0] for h in c.hits)
            alts = _uniq("`%s`" % _cell(h[3] or h[2]) for h in c.hits)
            records = _uniq(h[4] for h in c.hits)
            if c.level == "program":
                got = sorted(set().union(*(h[5] for h in c.hits)) & set(c.row.programs))
                level = "program (%s)" % ", ".join("`%s`" % p for p in got)
            else:
                level = "module only (scenario of %s)" % ", ".join(
                    "`%s`" % p for p in sorted(set().union(*(h[5] for h in c.hits))))
            result = "PASS"
        else:
            mods = c.modules or ["(none found)"]
            tags, alts, records = ["none"], ["-"], ["-"]
            level, result = "not covered", "-"
        lines.append("| %d | %s: %s | %s | %s | %s | %s | %s | %s | %s |" % (
            i, c.row.family, _cell(c.row.protocol), progs,
            ", ".join("`%s`" % m for m in mods), ", ".join(tags), "<br>".join(alts),
            level, result, ", ".join(records)))
    return "\n".join(lines)


def summary(covers: list[Cover]) -> str:
    prog = [c for c in covers if c.level == "program"]
    mod = [c for c in covers if c.level == "module"]
    none = [c for c in covers if c.level == "none"]
    text = ("Rows: %d. Covered: %d (%d at program level, %d at module level only). "
            "Not covered: %d" % (len(covers), len(prog) + len(mod), len(prog), len(mod), len(none)))
    if none:
        text += " (%s)" % "; ".join(c.row.protocol for c in none)
    text += "."
    if mod:
        text += " Module level only: %s." % "; ".join(c.row.protocol for c in mod)
    return text


def header() -> str:
    try:
        from tools.counts import commit
        rev = commit()
    except Exception:  # pragma: no cover - the table does not need git
        rev = "unknown"
    return ("Gate-level coverage of each row of README.md's protocol table, joined from "
            "scripts/gl/sdf_groups.txt and the two gate-level results files, at commit %s.\n"
            "Regenerate with `python -m tools.gl_coverage --header > docs/reviews/gl-coverage.md`.\n"
            % rev)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--header", action="store_true",
                    help="start with the two-line header of docs/reviews/gl-coverage.md")
    args = ap.parse_args(argv)
    covers, _ = coverage()
    if args.header:
        print(header())
    print(table(covers))
    print()
    print(summary(covers))
    return 0 if all(c.level != "none" for c in covers) else 1


if __name__ == "__main__":
    sys.exit(main())
