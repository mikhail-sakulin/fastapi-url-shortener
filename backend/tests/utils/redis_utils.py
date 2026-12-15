# В Redis по умолчанию 16 логических БД, номера 0...15
_REDIS_DB_COUNT = 16


def redis_db_for_worker(worker_id: str) -> int:
    """
    Номер логической БД Redis для воркера xdist, для "gw1" задается 1,
    без xdist для "master" задается 0.
    """
    if worker_id == "master":
        return 0

    # Символы "gw" начала строки отбрасываются, остается только номер
    db = int(worker_id[2:])

    if db >= _REDIS_DB_COUNT:
        raise RuntimeError(f"Воркеров xdist больше, чем БД в Redis: {worker_id}")

    return db
