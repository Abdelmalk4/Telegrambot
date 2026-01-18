"""
Supabase client initialization and management.
"""

from supabase import create_client, Client
from config import settings


_supabase_client: Client | None = None
_supabase_admin_client: Client | None = None


def get_supabase_client() -> Client:
    """
    Get Supabase client with anon key (for public operations).
    Uses singleton pattern for efficiency.
    """
    global _supabase_client
    if _supabase_client is None:
        _supabase_client = create_client(
            settings.supabase_url,
            settings.supabase_key
        )
    return _supabase_client


def get_supabase_admin_client() -> Client:
    """
    Get Supabase client with service role key (for admin operations).
    Use this for operations that bypass RLS policies.
    """
    global _supabase_admin_client
    if _supabase_admin_client is None:
        _supabase_admin_client = create_client(
            settings.supabase_url,
            settings.supabase_service_key
        )
    return _supabase_admin_client


def reset_clients():
    """Reset clients (useful for testing)."""
    global _supabase_client, _supabase_admin_client
    _supabase_client = None
    _supabase_admin_client = None
