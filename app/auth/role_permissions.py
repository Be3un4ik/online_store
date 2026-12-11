
ROLE_PERMISSIONS = {
    "admin": {
        "users": {"create", "read", "update", "delete"},
        "roles": {"create", "read", "update", "delete"},
        "products": {"create", "read", "update", "delete"},
        "categories": {"create", "read", "update", "delete"},
        "brands": {"create", "read", "update", "delete"},
        "orders": {"create", "read", "update", "delete"},
        "supplies": {"create", "read", "update", "delete"},
        "reports": {"read"},
        "reviews": {"read", "delete"},
        "carts": {"read"},
    },

    "manager": {
        "products": {"create", "read", "update"},
        "categories": {"create", "read", "update"},
        "brands": {"create", "read", "update"},
        "orders": {"read", "update"},
        "supplies": {"create", "read", "update"},
        "reports": {"read"},
        "reviews": {"read"},
    },

    "customer": {
        "products": {"read"},
        "categories": {"read"},
        "brands": {"read"},
        "orders": {"create", "read"},
        "reviews": {"create", "read", "update", "delete"},
        "carts": {"create", "read", "update", "delete"},
    },
}


def has_permission(
    role_name: str,
    resource: str,
    action: str
) -> bool:
    role_permissions = ROLE_PERMISSIONS.get(role_name, {})
    resource_permissions = role_permissions.get(resource, set())

    return action in resource_permissions
