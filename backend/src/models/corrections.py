LISTING = "seq, observation_id, density, created_at"


def insert(conn, dataset_id, items, actor_id):
    return [
        conn.execute(
            f"INSERT INTO density_corrections(dataset_id,observation_id,density,created_by) "
            f"VALUES (%s,%s,%s,%s) RETURNING {LISTING}",
            (dataset_id, item.observation_id, item.density, actor_id),
        ).fetchone()
        for item in items
    ]


def for_dataset(conn, dataset_id):
    """All corrections in registration order, as consumed by the compute worker."""
    return conn.execute(
        "SELECT seq, observation_id, density FROM density_corrections "
        "WHERE dataset_id=%s ORDER BY seq", (dataset_id,),
    ).fetchall()


def high_water(conn, dataset_id):
    return conn.execute(
        "SELECT COALESCE(MAX(seq), 0) AS mark FROM density_corrections WHERE dataset_id=%s",
        (dataset_id,),
    ).fetchone()["mark"]


def latest(conn, dataset_id, limit, offset):
    return conn.execute(
        f"SELECT {LISTING} FROM density_corrections WHERE dataset_id=%s "
        "ORDER BY seq DESC LIMIT %s OFFSET %s", (dataset_id, limit, offset),
    ).fetchall()
