from unittest.mock import MagicMock

import mat3ra.api_client.tools.job
import pytest
from mat3ra.ide.compute import Compute, QueueName
from mat3ra.jode import Job
from mat3ra.mcp_server.job import create_job, get_job_property, get_job_status, submit_job
from mat3ra.standata.materials import Materials

CLUSTER = {"hostname": "cluster-001.mat3ra.com", "queues": [{"name": "OF", "maxPPN": 8, "maxNodes": 1}]}
JOB = Job(
    _id="job-id",
    name="Job",
    status="pre-submission",
    owner={"slug": "account-slug"},
    _project={"_id": "project-id", "slug": "project-slug"},
    compute=Compute(queue=QueueName.OF).to_dict(),
)
SILICON = Materials.get_by_name_first_match("Silicon")
CREATE_JOB_CASES = [
    {
        "material_ids": ["m-1"],
        "workflow_name": "total_energy",
        "application_name": "espresso",
        "workflow": "Total Energy",
    },
    {
        "material_ids": ["m-1", "m-2", "m-3"],
        "workflow_name": "valence_band_offset",
        "application_name": "",
        "workflow": "Valence Band Offset (2D)",
    },
]
COMPUTE_ERRORS = [{"message": "Charge came before job finished"}]
JOB_STATUS_CASES = [{"compute": {"errors": COMPUTE_ERRORS}, "errors": COMPUTE_ERRORS}, {"compute": {}, "errors": None}]


@pytest.mark.parametrize("case", CREATE_JOB_CASES)
def test_create_job(case, client, monkeypatch):
    client.my_account.id = "account-id"
    client.clusters.list.return_value = [CLUSTER]
    client.projects.list.return_value = [{"_id": "project-id"}]
    client.materials.get.side_effect = lambda material_id: {**SILICON, "_id": material_id}
    api_client_create_job = MagicMock(return_value=JOB)
    monkeypatch.setattr(mat3ra.api_client.tools.job, "create_job", api_client_create_job)

    result = create_job(
        case["material_ids"], case["workflow_name"], "Job", "cluster-001", QueueName.OF, 4, case["application_name"]
    )

    arguments = api_client_create_job.call_args.kwargs
    compute = arguments["compute"].to_dict()
    assert arguments["workflow"].name == case["workflow"]
    assert [material.id for material in arguments["materials"]] == case["material_ids"]
    assert (arguments["project_id"], arguments["owner_id"], arguments["name"]) == ("project-id", "account-id", "Job")
    assert (compute["cluster"]["fqdn"], compute["queue"], compute["ppn"]) == (CLUSTER["hostname"], "OF", 4)
    assert result == {
        "job_id": "job-id",
        "name": "Job",
        "page_url": "https://platform.mat3ra.com/account-slug/projects/project-slug/jobs/job-id",
    }


def test_create_job_compute_defaults(client, monkeypatch):
    client.clusters.list.return_value = [CLUSTER, {"hostname": "cluster-002.mat3ra.com", "queues": []}]
    client.materials.get.return_value = SILICON
    api_client_create_job = MagicMock(return_value=JOB)
    monkeypatch.setattr(mat3ra.api_client.tools.job, "create_job", api_client_create_job)

    create_job(["m-1"], "total_energy", "Job", application_name="espresso")

    compute = api_client_create_job.call_args.kwargs["compute"].to_dict()
    assert (compute["cluster"]["fqdn"], compute["queue"], compute["ppn"]) == (CLUSTER["hostname"], "D", 1)


def test_submit_job(client):
    submit_job("job-id")
    client.jobs.submit.assert_called_once_with("job-id")


@pytest.mark.parametrize("case", JOB_STATUS_CASES)
def test_get_job_status(case, client):
    client.jobs.get.return_value = {"status": "error", "compute": case["compute"]}
    assert get_job_status("job-id") == {"status": "error", "errors": case["errors"]}


def test_get_job_property(client):
    stored_data = [{"name": "total_energy", "value": -215.6, "units": "eV"}]
    client.properties.get_for_job.return_value = stored_data
    assert get_job_property("job-id", "total_energy") == stored_data
    client.properties.get_for_job.assert_called_once_with("job-id", "total_energy")
