"""Compact console output for notebook tables."""
def display(value):
    print(value.to_string(index=False) if hasattr(value, "to_string") else value)
