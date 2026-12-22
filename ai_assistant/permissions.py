from delivery.api import _customer_for_request


def authenticated_customer(request):
    """Resolve the project's session-based Customer identity."""
    return _customer_for_request(request)


def is_admin_request(request, customer):
    return (
        request.session.get("is_admin") is True
        and customer.username.casefold() == "admin"
    )
