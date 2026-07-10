def clamp(min_val, max_val, value):
    """Clamp a value between min_val and max_val."""
    if value < min_val:
        return min_val
    if value > max_val:
        return max_val
    return value