class ResourceConflictError(Exception):
    """Raised when an operation conflicts with the current state of a resource (e.g. duplicate record)."""
    pass


class ResourceNotFoundError(Exception):
    """Raised when a requested resource is not found."""
    pass
