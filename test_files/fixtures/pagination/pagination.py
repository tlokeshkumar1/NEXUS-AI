def page_rows(rows, page, size):
    if page < 1 or size < 1:
        raise ValueError("Page and size must be positive")
    start = page * size
    return rows[start:start + size]
