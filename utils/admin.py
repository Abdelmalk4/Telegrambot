"""
Admin utility functions.
"""

from config import settings


def is_admin(user_id: int) -> bool:
    """Check if user is an authorized admin."""
    # Ensure admin_ids exists and is a list/set
    admin_ids = getattr(settings, "admin_ids", [])
    if not isinstance(admin_ids, (list, tuple, set)):
        # Fallback if it's a single ID or string
        try:
            admin_ids = [int(admin_ids)]
        except (ValueError, TypeError):
            return False
            
    return user_id in admin_ids
