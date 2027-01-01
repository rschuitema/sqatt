"""Tests for Plotly-based Jira age and PMI charts."""

from datetime import timedelta

import plotly.graph_objects as go

from src.jira import age, pmi


def _reset_pmi_factors():
    """Reset module-level PMI factor counters and defect lists."""

    for factor_map in pmi.STATUS_FACTORS.values():
        for entry in factor_map.values():
            entry["Count"] = 0
            entry["Defects"] = []


def test_age_create_plot_builds_grouped_plotly_bars():
    """Verify age.create_plot creates one grouped Plotly Bar trace per state."""

    sorted_defects = age.sort_defects_on_status_per_age(
        age.sort_defects_on_age(
            [
                age.Defect("ACID-1", timedelta(days=35), "New", "Old <bug>"),
                age.Defect("ACID-2", timedelta(days=2), "Solving", "Recent fix"),
            ]
        )
    )

    fig = age.create_plot(sorted_defects, "https://jira.example.com/")

    assert isinstance(fig, go.Figure)
    assert fig.layout.barmode == "group"
    assert len(fig.data) == len(age.STATES)
    assert all(isinstance(trace, go.Bar) for trace in fig.data)

    by_name = {trace.name: trace for trace in fig.data}
    assert list(by_name["New"].y) == [1, 0, 0, 0, 0]
    assert list(by_name["Solving"].y) == [0, 0, 0, 0, 1]
    assert "ACID-1" in by_name["New"].customdata[0]
    assert "&lt;bug&gt;" in by_name["New"].customdata[0]


def test_age_show_defects_writes_html(tmp_path):
    """Verify age.show_defects writes a standalone Plotly HTML file."""

    sorted_defects = age.sort_defects_on_status_per_age(age.sort_defects_on_age([]))
    output_file = tmp_path / "bars.html"

    fig = age.show_defects(sorted_defects, "https://jira.example.com", output_path=str(output_file), show_figure=False)

    assert isinstance(fig, go.Figure)
    assert output_file.is_file()
    content = output_file.read_text(encoding="utf-8")
    assert "Number of issues per state per age group" in content


def test_pmi_create_figure_and_write_html(tmp_path):
    """Verify pmi builds a Plotly table and escaped defect links."""

    class _FakeStatus:
        def __init__(self, name):
            self.name = name

    class _FakeFields:
        def __init__(self, status_name, summary):
            self.status = _FakeStatus(status_name)
            self.summary = summary

    class _FakeIssue:
        def __init__(self, key, status_name, summary):
            self.key = key
            self.fields = _FakeFields(status_name, summary)

    _reset_pmi_factors()
    try:
        score = pmi.calculate_pmi([_FakeIssue("ACID-10", "Analyzing", "Crash on <input>")])
        assert score == 80

        fig = pmi.create_pmi_figure(score)
        assert isinstance(fig, go.Figure)
        assert len(fig.data) == 1
        assert isinstance(fig.data[0], go.Table)
        assert list(fig.data[0].header.values) == ["", *pmi.SEVERITY_NAMES]
        assert list(fig.data[0].cells.values[1]) == [1, 0, 0, 0, 0]

        output_file = tmp_path / "data_table.html"
        pmi.show_pmi(score, "https://jira.example.com/", output_path=str(output_file), show_figure=False)
        content = output_file.read_text(encoding="utf-8")
        assert "PMI: 80" in content
        assert "https://jira.example.com/browse/ACID-10" in content
        assert "&lt;input&gt;" in content
    finally:
        _reset_pmi_factors()
