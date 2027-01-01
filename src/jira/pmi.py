"""Calculate the pondered maturity index for defects."""

import html

import plotly.graph_objects as go

from src.jira.jira_wrapper import login, get_open_defects

STATUS_NAMES = ["Analyzing", "Solving", "Verifying", "Closing", "Postponed"]
SEVERITY_NAMES = ["Severe", "Critical", "Major", "Minor", "Trivial"]

ANALYZING_FACTORS = {
    "Severe": {"Factor": 80, "Count": 0, "Defects": []},
    "Critical": {"Factor": 40, "Count": 0, "Defects": []},
    "Major": {"Factor": 20, "Count": 0, "Defects": []},
    "Minor": {"Factor": 0, "Count": 0, "Defects": []},
    "Trivial": {"Factor": 0, "Count": 0, "Defects": []},
}

SOLVING_FACTORS = {
    "Severe": {"Factor": 60, "Count": 0, "Defects": []},
    "Critical": {"Factor": 30, "Count": 0, "Defects": []},
    "Major": {"Factor": 15, "Count": 0, "Defects": []},
    "Minor": {"Factor": 0, "Count": 0, "Defects": []},
    "Trivial": {"Factor": 0, "Count": 0, "Defects": []},
}

VERIFYING_FACTORS = {
    "Severe": {"Factor": 40, "Count": 0, "Defects": []},
    "Critical": {"Factor": 20, "Count": 0, "Defects": []},
    "Major": {"Factor": 10, "Count": 0, "Defects": []},
    "Minor": {"Factor": 0, "Count": 0, "Defects": []},
    "Trivial": {"Factor": 0, "Count": 0, "Defects": []},
}

CLOSING_FACTORS = {
    "Severe": {"Factor": 20, "Count": 0, "Defects": []},
    "Critical": {"Factor": 10, "Count": 0, "Defects": []},
    "Major": {"Factor": 5, "Count": 0, "Defects": []},
    "Minor": {"Factor": 0, "Count": 0, "Defects": []},
    "Trivial": {"Factor": 0, "Count": 0, "Defects": []},
}

POSTPONED_FACTORS = {
    "Severe": {"Factor": 0, "Count": 0, "Defects": []},
    "Critical": {"Factor": 0, "Count": 0, "Defects": []},
    "Major": {"Factor": 0, "Count": 0, "Defects": []},
    "Minor": {"Factor": 0, "Count": 0, "Defects": []},
    "Trivial": {"Factor": 0, "Count": 0, "Defects": []},
}

STATUS_FACTORS = {
    "Analyzing": ANALYZING_FACTORS,
    "Solving": SOLVING_FACTORS,
    "Verifying": VERIFYING_FACTORS,
    "Closing": CLOSING_FACTORS,
    "Postponed": POSTPONED_FACTORS,
}

PMI_FACTORS = {
    "New": ANALYZING_FACTORS,
    "To_Do": ANALYZING_FACTORS,
    "To_Analyzing": ANALYZING_FACTORS,
    "Analyzing": ANALYZING_FACTORS,
    "Analyzing_Done": SOLVING_FACTORS,
    "To_Solving": SOLVING_FACTORS,
    "Solving": SOLVING_FACTORS,
    "Solving_Done": VERIFYING_FACTORS,
    "To_Reviewing": VERIFYING_FACTORS,
    "Reviewing": VERIFYING_FACTORS,
    "To_Verifying": VERIFYING_FACTORS,
    "Verifying": VERIFYING_FACTORS,
    "Verifying_Done": CLOSING_FACTORS,
    "Reviewing_Done": CLOSING_FACTORS,
    "Closing": CLOSING_FACTORS,
    "Postponed": POSTPONED_FACTORS,
    "Blocked": POSTPONED_FACTORS,
}


def calculate_pmi(open_defects):
    """Calculate the PMI."""

    pmi = 0
    for issue in open_defects:
        issue_status = issue.fields.status.name
        issue_severity = "Severe"

        if issue_status in PMI_FACTORS:
            PMI_FACTORS[issue_status][issue_severity]["Count"] += 1
            PMI_FACTORS[issue_status][issue_severity]["Defects"].append((issue.key, issue.fields.summary))
            pmi += PMI_FACTORS[issue_status][issue_severity]["Factor"]

    return pmi


def build_pmi_table_data():
    """Build column values for the PMI Plotly table."""

    columns = [list(STATUS_NAMES)]
    for severity in SEVERITY_NAMES:
        columns.append([STATUS_FACTORS[status][severity]["Count"] for status in STATUS_NAMES])
    return columns


def build_issue_details_html(url):
    """Build an escaped HTML list of defects grouped by status and severity."""

    base_url = html.escape(url.rstrip("/"))
    sections = []
    for status in STATUS_NAMES:
        for severity in SEVERITY_NAMES:
            defects = STATUS_FACTORS[status][severity]["Defects"]
            if not defects:
                continue
            items = []
            for issue_name, issue_summary in defects:
                safe_name = html.escape(str(issue_name))
                safe_summary = html.escape(str(issue_summary))
                items.append(f'<li><a href="{base_url}/browse/{safe_name}">{safe_name}</a>: {safe_summary}</li>')
            header = f"<h3>Issues with status {html.escape(status)} and severity {html.escape(severity)}</h3>"
            sections.append(f"{header}<ul>{''.join(items)}</ul>")
    return "\n".join(sections)


def create_pmi_figure(pmi):
    """Create the Plotly table figure showing PMI counts by status and severity."""

    header_values = ["", *SEVERITY_NAMES]
    cell_values = build_pmi_table_data()

    fig = go.Figure(
        data=[
            go.Table(
                header={"values": header_values, "align": "left"},
                cells={"values": cell_values, "align": "left"},
            )
        ]
    )
    fig.update_layout(title_text=f"PMI: {pmi}", width=600, height=350)
    return fig


def show_pmi(pmi, url, output_path="data_table.html", show_figure=True):
    """Write the PMI table report to HTML and optionally open it."""

    fig = create_pmi_figure(pmi)
    table_html = fig.to_html(full_html=True, include_plotlyjs="cdn")
    details_html = build_issue_details_html(url)
    if details_html:
        table_html = table_html.replace("</body>", f"{details_html}\n</body>")
    with open(output_path, "w", encoding="utf-8") as output_file:
        output_file.write(table_html)
    if show_figure:
        fig.show()
    return fig


def analyze_pmi(url, username, password):
    """Analyze the PMI."""

    jira = login(url, username, password)
    open_defects = get_open_defects(jira)

    pmi = calculate_pmi(open_defects)
    show_pmi(pmi, url)
