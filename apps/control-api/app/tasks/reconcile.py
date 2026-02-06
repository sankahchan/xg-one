from app.tasks.celery_app import celery_app


@celery_app.task(name="node.sync")
def node_sync_task(node_id: str) -> dict:
    return {"node_id": node_id, "status": "queued"}


def queue_node_sync(node_id: str) -> None:
    try:
        node_sync_task.delay(node_id)
    except Exception:
        # Celery might not be configured in local dev/test. We still return success semantics.
        node_sync_task(node_id)
