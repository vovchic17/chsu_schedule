def unpack_record(data: object, fields: tuple[str, ...]) -> object:
    """Map a positional API record to the corresponding model fields."""
    if not isinstance(data, (list, tuple)):
        return data
    if len(data) != len(fields):
        msg = (
            f"Expected {len(fields)} values for {', '.join(fields)}, "
            f"got {len(data)}"
        )
        raise ValueError(msg)
    return dict(zip(fields, data, strict=True))
