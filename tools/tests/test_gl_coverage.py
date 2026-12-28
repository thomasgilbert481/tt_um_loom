"""tools/gl_coverage.py on the repo: every protocol-table row has a gate-level scenario."""

from tools import gl_coverage as g


def test_readme_table_has_175_rows_with_programs():
    rows = g.readme_rows()
    assert len(rows) >= 175
    assert all(r.programs for r in rows)
    programs = g.firmware_programs()
    assert all(p in programs for r in rows for p in r.programs)


def test_every_group_has_a_pass_line():
    groups = g.read_groups()
    results = g.read_results()
    assert len(groups) >= 162
    assert set(groups) == set(results)
    assert all(r.result == "PASS" for rs in results.values() for r in rs)
    assert sum(len(r.scenarios) for rs in results.values() for r in rs) >= 226


def test_filter_alternative_picks_the_matching_branch():
    assert g.filter_alternative("(test_a|test_b_rate_1)$", "test_b_rate_1") == "test_b_rate_1$"
    assert g.filter_alternative("test_x", "test_x_y") == "test_x"
    assert g.filter_alternative("(test_a)$", "test_b") is None


def test_every_row_is_covered():
    covers, _ = g.coverage()
    missing = [c.row.protocol for c in covers if c.level == "none"]
    assert missing == [], "rows with no gate-level scenario: %s" % missing
    assert g.main([]) == 0
