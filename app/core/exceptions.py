# Domain exceptions handled by FastAPI middleware for HTTP responses
class ResourceConflictError(Exception):
    pass


class ResourceNotFoundError(Exception):
    pass


class ExternalTelephonyError(Exception):
    pass
