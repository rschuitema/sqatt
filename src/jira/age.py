"""Show age report of jira tickets."""

import argparse
import html
from datetime import timedelta, datetime

import plotly.graph_objects as go

from src.jira.jira_wrapper import login, get_open_defects

AGE_GROUPS = [">30 days", "20-30 days", "10-20 days", "5-10 days", "<5 days"]
STATES = ["New", "Analyzing", "Solving", "Verifying", "Closing", "Postponed"]
PALETTE = ["#c9d9d3", "#718dbf", "#e84d60", "#111111", "#B200FF", "#7F92FF"]


class Defect(dict):
    """Represents a jira issue."""

    name = None
    age = None
    status = None
    summary = None

    def __init__(self, name, age, status, summary):
        """Construct the Defect."""

        dict.__init__(self, name=name, age=age, status=status, summary=summary)
        self.name = name
        self.age = age
        self.status = status
        self.summary = summary


def parse_arguments(args):
    """Parse the commandline arguments."""

    parser = argparse.ArgumentParser()
    parser.add_argument("--version", action="version", version="%(prog)s 2.0")
    parser.add_argument("url", help="The url to the Jira database")
    parser.add_argument("username", help="The Jira username")
    parser.add_argument("password", help="The Jira password")

    return parser.parse_args(args)


def format_issue_hover(issues, url):
    """Format issue links and summaries for Plotly hover text."""

    if not issues:
        return "No issues"

    base_url = url.rstrip("/")
    lines = []
    for issue in issues:
        name = html.escape(str(issue.name))
        summary = html.escape(str(issue.summary))
        lines.append(f'<a href="{html.escape(base_url)}/browse/{name}">{name}</a>: {summary}')
    return "<br>".join(lines)


def create_plot(sorted_defects, url):
    """Create the Plotly grouped bar chart for open defects by age and status."""

    data = count_issues_per_state(sorted_defects)
    fig = go.Figure()

    for state, color in zip(STATES, PALETTE):
        hover_details = [format_issue_hover(sorted_defects[age][state], url) for age in AGE_GROUPS]
        fig.add_trace(
            go.Bar(
                name=state,
                x=AGE_GROUPS,
                y=data[state],
                marker_color=color,
                marker_line={"color": "white", "width": 1},
                customdata=hover_details,
                hovertemplate=(
                    "<b>%{x}</b> — " + html.escape(state) + "<br>Count: %{y}<br>%{customdata}<extra></extra>"
                ),
            )
        )

    fig.update_layout(
        barmode="group",
        title="Number of issues per state per age group",
        width=1000,
        height=400,
        xaxis={"title": "Age group", "tickangle": 45, "showgrid": False},
        yaxis={"title": "Number of issues", "rangemode": "tozero"},
    )
    return fig


def show_defects(sorted_defects, url, output_path="bars.html", show_figure=True):
    """Write the defect age report to HTML and optionally open it."""

    fig = create_plot(sorted_defects, url)
    fig.write_html(output_path)
    if show_figure:
        fig.show()
    return fig


def count_issues_per_state(sorted_defects):
    """Count the number of issues per status across age buckets."""

    data = {state: [0] * len(AGE_GROUPS) for state in STATES}
    data["Age"] = list(AGE_GROUPS)

    for index, age in enumerate(AGE_GROUPS):
        issues = sorted_defects[age]
        for state in STATES:
            data[state][index] = len(issues[state])

    return data


def get_issue_age(issue):
    """Get the age of an issue."""

    issue_creation_date = datetime.fromisoformat(issue.fields.created.split("+", 1)[0])
    issue_age = datetime.now() - issue_creation_date
    return issue_age


def convert_defects(open_defects):
    """Convert jira issues into Defect objects."""

    issues = []
    for issue in open_defects:
        issue_age = get_issue_age(issue)
        issue_id = issue.key
        issue_status = issue.fields.status.name
        issue_summary = issue.fields.summary
        issues.append(Defect(issue_id, issue_age, issue_status, issue_summary))
    return issues


def sort_defects_on_age(defects):
    """Sort the defects into age groups."""

    age_buckets = {age: [] for age in AGE_GROUPS}

    for issue in defects:
        if issue.age > timedelta(days=30):
            age_buckets[">30 days"].append(issue)
        elif issue.age > timedelta(days=20):
            age_buckets["20-30 days"].append(issue)
        elif issue.age > timedelta(days=10):
            age_buckets["10-20 days"].append(issue)
        elif issue.age > timedelta(days=5):
            age_buckets["5-10 days"].append(issue)
        else:
            age_buckets["<5 days"].append(issue)

    return age_buckets


def sort_defects_on_status(defects):
    """Sort the defects on status."""

    buckets = [
        ["New", "To Do"],
        ["Analyzing", "To_Analyzing"],
        ["Solving", "Analyzing_done", "To_Solving"],
        ["Verifying", "To_Reviewing", "Reviewing", "To_Verifying"],
        ["Closing", "Reviewing_Done", "Verifying_Done"],
        ["Postponed", "Blocked"],
    ]

    status_buckets = {state: [] for state in STATES}

    for issue in defects:
        for bucket in buckets:
            if issue.status in bucket:
                status_buckets[bucket[0]].append(issue)

    return status_buckets


def sort_defects_on_status_per_age(defects):
    """Sort the defects on status per age group."""

    age_buckets = {age: sort_defects_on_status(issues) for age, issues in defects.items()}
    return age_buckets


def analyze_issue_age(url, username, password):
    """Start of the program."""

    jira = login(url, username, password)

    open_defects = get_open_defects(jira)
    defects = convert_defects(open_defects)

    sorted_defects = sort_defects_on_age(defects)
    sorted_defects = sort_defects_on_status_per_age(sorted_defects)

    show_defects(sorted_defects, url)
