from psycopg.types.json import Jsonb


LISTING = "seq, dataset_id, run_id, channels, holdout_density_mae, correction_seq, created_at"


def insert(conn, dataset_id, run_id, channels, mae, correction_seq, actor_id):
    return conn.execute(
        f"INSERT INTO press_starts(dataset_id,run_id,channels,holdout_density_mae,correction_seq,created_by) "
        f"VALUES (%s,%s,%s,%s,%s,%s) RETURNING {LISTING}",
        (dataset_id, run_id, Jsonb(channels), mae, correction_seq, actor_id),
    ).fetchone()


def latest(conn, dataset_id, limit, offset):
    return conn.execute(
        f"SELECT {LISTING} FROM press_starts WHERE dataset_id=%s "
        "ORDER BY seq DESC LIMIT %s OFFSET %s", (dataset_id, limit, offset),
    ).fetchall()
