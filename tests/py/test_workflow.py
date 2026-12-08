import pytest
from mat3ra.mcp_server.workflow import get_workflow, list_standata_workflows

ESPRESSO_TOTAL_ENERGY = {"name": "Total Energy", "application": "espresso"}
GET_WORKFLOW_CASES = [
    {"name": "Total Energy", "application_name": "espresso", "workflow": ESPRESSO_TOTAL_ENERGY},
    {"name": "total_energy", "application_name": "espresso", "workflow": ESPRESSO_TOTAL_ENERGY},
    {
        "name": "Band Structure",
        "application_name": "espresso",
        "workflow": {"name": "Band Structure", "application": "espresso"},
    },
]
GET_WORKFLOW_ERROR_CASES = [
    {"name": "QE", "application_name": "", "candidate": "{'name': 'Total Energy', 'application': 'espresso'}"},
    {"name": "TE", "application_name": "", "candidate": "{'name': 'Jupyter Notebook', 'application': 'jupyterLab'}"},
    {"name": "Total Energy", "application_name": "", "candidate": "{'name': 'Total Energy', 'application': 'vasp'}"},
]


@pytest.mark.parametrize("case", GET_WORKFLOW_CASES)
def test_get_workflow(case):
    workflow = get_workflow(case["name"], case["application_name"])
    assert {"name": workflow["name"], "application": workflow["application"]["name"]} == case["workflow"]


@pytest.mark.parametrize("case", GET_WORKFLOW_ERROR_CASES)
def test_get_workflow_ambiguous(case):
    with pytest.raises(ValueError) as error:
        get_workflow(case["name"], case["application_name"])
    assert case["candidate"] in str(error.value)


def test_list_standata_workflows():
    assert list_standata_workflows("total_energy", "espresso") == [ESPRESSO_TOTAL_ENERGY]
