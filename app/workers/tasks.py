from __future__ import annotations

from celery import shared_task


@shared_task(name="app.tasks.process_research")
def process_research(brand_id: str) -> dict[str, str]:
    return {"status": "queued", "brand_id": brand_id}


@shared_task(name="app.tasks.retry_failed_request")
def retry_failed_request(job_id: str) -> dict[str, str]:
    return {"status": "requeued", "job_id": job_id}
