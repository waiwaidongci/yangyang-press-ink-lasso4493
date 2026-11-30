import json
import logging

from src.database import pool
from src.domain import algorithm, decision
from src.domain import corrections as overlay
from src.domain.contract import Parameters
from src.models import audit, corrections, datasets, runs


logger = logging.getLogger(__name__)


def revalidation(result, rows, baseline):
    """Compare the corrected selection with the roster the ink table already received.

    Surviving old test items are re-validated alone on the unchanged holdout split;
    newly selected items are listed for their own review (新入选的测项另审).
    """
    old_retained = [record["id"] for record in baseline["report"]["artifact"]["records"] if record["retained"]]
    new_retained = result["diagnostics"]["retained"]
    surviving = [channel for channel in old_retained if channel in set(new_retained)]
    dropped = [channel for channel in old_retained if channel not in set(new_retained)]
    newly = [channel for channel in new_retained if channel not in set(old_retained)]
    mae = algorithm.reevaluate(rows, surviving) if surviving else None
    return {
        "baseline_run_id": str(baseline["id"]),
        "baseline_retained": old_retained,
        "retained": new_retained,
        "surviving": surviving,
        "dropped": dropped,
        "newly_selected": newly,
        "holdout_density_mae": mae,
        "threshold": decision.RULE["threshold"],
        "printable": mae is not None and mae <= decision.RULE["threshold"],
    }


def process_one():
    with pool.connection() as conn:
        job = runs.claim(conn)
        if job is None:
            return False
        dataset = datasets.retrieve(conn, job["dataset_id"])
        registered = corrections.for_dataset(conn, job["dataset_id"])
        baseline = runs.latest_approved(conn, job["dataset_id"])
    report = None
    failure = None
    try:
        parameters = Parameters.model_validate(job["parameters"])
        rows = overlay.apply(dataset["rows"], registered)
        result = algorithm.evaluate(rows, parameters)
        records = result["records"]
        if not records or any(set(record) != set(records[0]) for record in records):
            raise ValueError("Calculation returned inconsistent output rows.")
        recheck = revalidation(result, rows, baseline) if baseline is not None else None
        if recheck is not None:
            result["revalidation"] = recheck
            for record in records:
                if record["id"] in recheck["newly_selected"]:
                    record["review"] = True
        report = {
            "dataset_sha256": dataset["checksum"],
            "effective_sha256": overlay.checksum(rows),
            "corrections": {
                "applied": len(registered),
                "registry_seq": registered[-1]["seq"] if registered else 0,
            },
            "observations": dataset["row_count"],
            "metrics": result["metrics"],
            "diagnostics": result["diagnostics"],
            "revalidation": recheck,
            "handoff": decision.handoff(result),
            "artifact": {"columns": list(records[0]), "records": records},
        }
        json.dumps(report, allow_nan=False)
    except ValueError as error:
        failure = str(error)[:300]
        report = None
    except Exception:
        logger.exception("Run %s failed", job["id"])
        failure = "Calculation failed. Review the runtime log and submit a new run."
        report = None
    with pool.connection() as conn:
        saved = runs.finish(conn, job["id"], job["claim_token"], report, failure)
        if saved:
            audit.record(conn, job["created_by"], "run.failed" if failure else "run.succeeded", job["id"], {"attempt": job["attempts"]})
    return True
