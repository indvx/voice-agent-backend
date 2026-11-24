# Domain exceptions handled by FastAPI middleware for 409 and 404 responses
class ResourceConflictError(Exception):
    pass


class ResourceNotFoundError(Exception):
    pass
