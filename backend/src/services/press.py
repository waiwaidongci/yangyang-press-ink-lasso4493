from src.database import pool
from src.enums import RunState, Verdict
from src.errors import Problem
from src.models import audit, corrections, datasets, press_starts, reviews, runs


def start(dataset_id, run_id, actor_id):
    """Start the press for a batch with the test items validated at that moment."""
    with pool.connection() as conn:
        # The batch lock serializes press starts against correction registration.
        dataset = datasets.retrieve(conn, dataset_id, lock=True)
        if dataset is None:
            raise Problem(404, "dataset_missing", "Observation batch was not found.")
        run = runs.retrieve(conn, run_id)
        if run is None or run["dataset_id"] != dataset_id:
            raise Problem(404, "run_missing", "Run was not found for this batch.")
        if run["state"] != RunState.SUCCEEDED:
            raise Problem(409, "run_not_complete", "Printing requires a successful run.")
        review = reviews.retrieve(conn, run_id)
        if review is None or review["verdict"] != Verdict.APPROVE:
            raise Problem(409, "release_not_approved", "Printing requires reviewer approval.")
        report = run["report"]
        high_water = report.get("corrections", {}).get("registry_seq", 0)
        if corrections.high_water(conn, dataset_id) != high_water:
            # A result that misses an already registered correction must not be released.
            raise Problem(409, "stale_corrections",
                          "Registered density corrections are missing from this run. Wait for the recompute.")
        revalidation = report.get("revalidation")
        if revalidation is not None:
            if not revalidation["printable"]:
                raise Problem(409, "press_stopped",
                              "No old test items survived revalidation. The press stays stopped.")
            channels = revalidation["surviving"]
            mae = revalidation["holdout_density_mae"]
        else:
            channels = report["diagnostics"]["retained"]
            mae = report["metrics"]["holdout_density_mae"]
        item = press_starts.insert(conn, dataset_id, run_id, channels, mae, high_water, actor_id)
        audit.record(conn, actor_id, "press.started", dataset_id,
                     {"run_id": str(run_id), "channels": channels,
                      "holdout_density_mae": mae, "correction_seq": high_water,
                      "registry_seq": item["seq"]})
        return item


def history(dataset_id, limit, offset):
    with pool.connection() as conn:
        if datasets.retrieve(conn, dataset_id) is None:
            raise Problem(404, "dataset_missing", "Observation batch was not found.")
        return press_starts.latest(conn, dataset_id, limit, offset)
