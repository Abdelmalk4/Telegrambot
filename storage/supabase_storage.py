"""
Supabase Storage for payment proof uploads.
"""

import hashlib
import io
from datetime import datetime
from typing import Optional, Tuple
import aiofiles
import httpx

from database.supabase_client import get_supabase_admin_client


class SupabaseStorage:
    """Handle file storage using Supabase Storage."""
    
    BUCKET_NAME = "payment-proofs"
    ALLOWED_EXTENSIONS = {"jpg", "jpeg", "png", "pdf"}
    MAX_FILE_SIZE = 10 * 1024 * 1024  # 10 MB
    
    def __init__(self):
        self.client = get_supabase_admin_client()

    @staticmethod
    def get_file_extension(filename: str) -> str:
        """Extract file extension from filename."""
        if "." in filename:
            return filename.rsplit(".", 1)[1].lower()
        return ""

    @staticmethod
    def is_valid_extension(extension: str) -> bool:
        """Check if file extension is allowed."""
        return extension.lower() in SupabaseStorage.ALLOWED_EXTENSIONS

    @staticmethod
    def calculate_hash(file_bytes: bytes) -> str:
        """Calculate SHA-256 hash of file content."""
        return hashlib.sha256(file_bytes).hexdigest()

    def generate_file_path(self, user_id: int, payment_id: int, extension: str) -> str:
        """Generate storage path for payment proof."""
        timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
        return f"{user_id}/{payment_id}_{timestamp}.{extension}"

    async def upload_payment_proof(
        self, 
        file_bytes: bytes, 
        user_id: int, 
        payment_id: int, 
        filename: str
    ) -> Tuple[bool, str, str]:
        """
        Upload payment proof to Supabase Storage.
        
        Returns:
            Tuple of (success, file_path or error_message, file_hash)
        """
        # Validate file size
        if len(file_bytes) > self.MAX_FILE_SIZE:
            return False, f"File too large. Maximum size is {self.MAX_FILE_SIZE // (1024*1024)}MB", ""
        
        # Validate extension
        extension = self.get_file_extension(filename)
        if not extension:
            extension = "jpg"  # Default for photos without extension
        
        if not self.is_valid_extension(extension):
            return False, f"Invalid file type. Allowed: {', '.join(self.ALLOWED_EXTENSIONS)}", ""
        
        # Calculate hash for duplicate detection
        file_hash = self.calculate_hash(file_bytes)
        
        # Generate storage path
        file_path = self.generate_file_path(user_id, payment_id, extension)
        
        try:
            # Upload to Supabase Storage
            self.client.storage.from_(self.BUCKET_NAME).upload(
                path=file_path,
                file=file_bytes,
                file_options={"content-type": self._get_content_type(extension)}
            )
            return True, file_path, file_hash
        except Exception as e:
            return False, f"Upload failed: {str(e)}", ""

    def _get_content_type(self, extension: str) -> str:
        """Get MIME type for file extension."""
        content_types = {
            "jpg": "image/jpeg",
            "jpeg": "image/jpeg",
            "png": "image/png",
            "pdf": "application/pdf",
        }
        return content_types.get(extension.lower(), "application/octet-stream")

    def get_public_url(self, file_path: str) -> str:
        """Get public URL for a stored file."""
        return self.client.storage.from_(self.BUCKET_NAME).get_public_url(file_path)

    def get_signed_url(self, file_path: str, expires_in: int = 3600) -> str:
        """Get signed URL for private file access (expires in seconds)."""
        response = self.client.storage.from_(self.BUCKET_NAME).create_signed_url(
            file_path, expires_in
        )
        return response.get("signedURL", "")

    async def download_file(self, file_path: str) -> Optional[bytes]:
        """Download file from storage."""
        try:
            response = self.client.storage.from_(self.BUCKET_NAME).download(file_path)
            return response
        except Exception:
            return None

    def delete_file(self, file_path: str) -> bool:
        """Delete file from storage."""
        try:
            self.client.storage.from_(self.BUCKET_NAME).remove([file_path])
            return True
        except Exception:
            return False


# Global storage instance
storage = SupabaseStorage()
