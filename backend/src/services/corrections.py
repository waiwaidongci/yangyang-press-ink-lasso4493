from src.cache import wake_worker
from src.database import pool
from src.errors import Problem
from src.models import audit, corrections, datasets, runs


def register(dataset_id, items, actor_id):
    """Register late density corrections and queue the recompute unprinted batches wait for."""
    with pool.connection() as conn:
        # Locking the batch serializes corrections against press starts so whichever
        # transaction commits first counts as registered first (按登记先后处理).
        dataset = datasets.retrieve(conn, dataset_id, lock=True)
        if dataset is None:
            raise Problem(404, "dataset_missing", "Observation batch was not found.")
        known = {row["id"] for row in dataset["rows"]}
        unknown = sorted({item.observation_id for item in items if item.observation_id not in known})
        if unknown:
            raise Problem(422, "unknown_observation", f"Unknown observation IDs: {', '.join(unknown)}.")
        saved = corrections.insert(conn, dataset_id, items, actor_id)
        audit.record(conn, actor_id, "correction.registered", dataset_id,
                     {"corrections": len(saved), "registry_seq": saved[-1]["seq"]})
        rerun = None
        parameters = runs.latest_parameters(conn, dataset_id)
        if parameters is not None:
            rerun, _ = runs.enqueue(conn, dataset_id, parameters, actor_id, None)
            audit.record(conn, actor_id, "run.queued", rerun["id"],
                         {"dataset_id": str(dataset_id), "reason": "density_corrections"})
    if rerun is not None:
        wake_worker()
    return saved


def list_corrections(dataset_id, limit, offset):
    with pool.connection() as conn:
        if datasets.retrieve(conn, dataset_id) is None:
            raise Problem(404, "dataset_missing", "Observation batch was not found.")
        return corrections.latest(conn, dataset_id, limit, offset)
