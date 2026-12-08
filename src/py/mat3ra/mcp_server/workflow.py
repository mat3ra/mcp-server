from mat3ra.standata.filename_search import canonicalize
from mat3ra.standata.workflows import WorkflowStandata

from .server import app


def get_workflow_standata(application_name: str) -> type[WorkflowStandata]:
    """
    Returns the Standata workflows of the application, or all of them when application_name is empty.
    """
    return WorkflowStandata.filter_by_application(application_name) if application_name else WorkflowStandata


def get_workflow(name: str, application_name: str = "") -> dict:
    """
    Returns the Standata workflow named name, else the only one whose filename contains it, or raises with candidates.
    """
    workflows = get_workflow_standata(application_name)
    matches = [
        workflow for workflow in workflows.get_as_list() if canonicalize(workflow["name"]) == canonicalize(name)
    ] or workflows.get_by_name(name)
    if len(matches) != 1:
        candidates = list_standata_workflows(name, application_name) or list_standata_workflows("", application_name)
        raise ValueError(f"'{name}' matches {len(matches)} Standata workflows. Candidates: {candidates}")
    return matches[0]


@app.tool()
def list_standata_workflows(query: str = "", application_name: str = "") -> list[dict]:
    """
    Returns name and application of the Standata workflows whose filename contains query, of application_name if set.
    """
    workflows = get_workflow_standata(application_name)
    return [
        {"name": workflow["name"], "application": workflow["application"]["name"]}
        for workflow in (workflows.get_by_name(query) if query else workflows.get_as_list())
    ]
