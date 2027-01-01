def root_cause(bad_rows, rows, ms, usual_rows, usual_ms):
    # order matters: a data problem can also make a run slow
    if bad_rows > 0:
        return "bad_data"
    if rows > 2 * usual_rows:
        return "volume"
    if ms > 5 * usual_ms:
        return "blocking"
    return "unknown"