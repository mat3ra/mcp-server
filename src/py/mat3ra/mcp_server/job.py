import mat3ra.api_client.tools.job
from mat3ra.api_client.constants import _build_base_url
from mat3ra.ide.compute import Compute, QueueName
from mat3ra.made.material import Material
from mat3ra.wode.workflows import Workflow

from .credential_source import credential_source
from .server import app
from .workflow import get_workflow


@app.tool()
def create_job(
    material_ids: list[str],
    workflow_name: str,
    job_name: str,
    cluster_name: str = "",
    queue_name: QueueName = QueueName.D,
    processors_per_node: int = Compute.model_fields["ppn"].default,
    application_name: str = "",
) -> dict:
    """
    Creates an unsubmitted job from account materials and a Standata workflow; returns its id, name and page URL.
    """
    client = credential_source.get_api_client()
    owner_id = client.my_account.id
    cluster = next(cluster for cluster in client.clusters.list() if cluster_name in cluster["hostname"])
    job = mat3ra.api_client.tools.job.create_job(
        api_client=client,
        materials=[Material.create(client.materials.get(material_id)) for material_id in material_ids],
        workflow=Workflow.create(get_workflow(workflow_name, application_name)),
        project_id=client.projects.list({"isDefault": True, "owner._id": owner_id})[0]["_id"],
        owner_id=owner_id,
        prefix=job_name,
        compute=Compute(cluster=cluster, queue=queue_name, ppn=processors_per_node),
    )
    job_path = f"/{job.owner['slug']}/projects/{job.project.slug}/jobs/{job.id}"
    return {
        "job_id": job.id,
        "name": job.name,
        "page_url": _build_base_url(client.host, client.port, client.secure, job_path),
    }


@app.tool()
def submit_job(job_id: str) -> None:
    """
    Submits the job to its cluster queue.
    """
    credential_source.get_api_client().jobs.submit(job_id)


@app.tool()
def job_status(job_id: str) -> dict:
    """
    Returns the job's status and compute errors.
    """
    job = credential_source.get_api_client().jobs.get(job_id)
    return {"status": job["status"], "errors": job["compute"].get("errors")}


@app.tool()
def get_property(job_id: str, property_name: str) -> list[dict]:
    """
    Returns the job's stored data for the property (e.g. "total_energy": value and units), one entry per unit.
    """
    return credential_source.get_api_client().properties.get_for_job(job_id, property_name)
