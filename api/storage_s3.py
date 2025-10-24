"""
MinIO/S3 Storage Client
Wrapper for object storage operations with presigned URL support
"""
import os
import logging
from typing import Optional, List
from pathlib import Path
from datetime import timedelta

logger = logging.getLogger(__name__)


class StorageClient:
    """MinIO/S3 client wrapper for object storage operations"""
    
    def __init__(
        self,
        endpoint: Optional[str] = None,
        access_key: Optional[str] = None,
        secret_key: Optional[str] = None,
        secure: bool = False,
        default_bucket: str = "cosmicpulse"
    ):
        """
        Initialize storage client
        
        Args:
            endpoint: MinIO endpoint (e.g., 'localhost:9000')
            access_key: Access key ID
            secret_key: Secret access key
            secure: Use HTTPS (default: False for local dev)
            default_bucket: Default bucket name
        """
        self.endpoint = endpoint or os.getenv("MINIO_ENDPOINT", "localhost:9000")
        self.access_key = access_key or os.getenv("MINIO_ACCESS_KEY", "cosmic")
        self.secret_key = secret_key or os.getenv("MINIO_SECRET_KEY", "cosmic123")
        self.secure = secure or os.getenv("MINIO_SECURE", "false").lower() == "true"
        self.default_bucket = default_bucket
        
        # Lazy-load minio client
        self._client = None
        
    @property
    def client(self):
        """Lazy-load MinIO client"""
        if self._client is None:
            try:
                from minio import Minio
                self._client = Minio(
                    self.endpoint,
                    access_key=self.access_key,
                    secret_key=self.secret_key,
                    secure=self.secure
                )
                logger.info(f"MinIO client initialized: {self.endpoint}")
            except ImportError:
                logger.error("minio package not installed. Install with: pip install minio")
                raise
        return self._client
    
    def ensure_bucket(self, bucket: str) -> bool:
        """
        Ensure bucket exists, create if it doesn't
        
        Args:
            bucket: Bucket name
            
        Returns:
            True if bucket exists or was created
        """
        try:
            if not self.client.bucket_exists(bucket):
                self.client.make_bucket(bucket)
                logger.info(f"Created bucket: {bucket}")
                return True
            return True
        except Exception as e:
            logger.error(f"Failed to ensure bucket {bucket}: {e}")
            return False
    
    def put_object(
        self,
        local_path: str,
        bucket: Optional[str] = None,
        key: Optional[str] = None
    ) -> str:
        """
        Upload a file to MinIO
        
        Args:
            local_path: Path to local file
            bucket: Bucket name (default: self.default_bucket)
            key: Object key/path in bucket (default: filename)
            
        Returns:
            S3-style URL (s3://bucket/key)
        """
        bucket = bucket or self.default_bucket
        
        # Ensure bucket exists
        self.ensure_bucket(bucket)
        
        # Default key to filename if not provided
        if key is None:
            key = Path(local_path).name
        
        try:
            # Get file size
            file_size = os.path.getsize(local_path)
            
            # Upload file
            self.client.fput_object(bucket, key, local_path)
            
            logger.info(f"Uploaded {local_path} to {bucket}/{key} ({file_size} bytes)")
            
            # Return S3-style URL
            return f"s3://{bucket}/{key}"
            
        except Exception as e:
            logger.error(f"Failed to upload {local_path} to {bucket}/{key}: {e}")
            raise
    
    def get_presigned_url(
        self,
        bucket: str,
        key: str,
        expires: int = 3600
    ) -> str:
        """
        Generate a presigned URL for temporary access
        
        Args:
            bucket: Bucket name
            key: Object key
            expires: Expiration time in seconds (default: 1 hour)
            
        Returns:
            Presigned URL
        """
        try:
            url = self.client.presigned_get_object(
                bucket,
                key,
                expires=timedelta(seconds=expires)
            )
            logger.debug(f"Generated presigned URL for {bucket}/{key} (expires in {expires}s)")
            return url
        except Exception as e:
            logger.error(f"Failed to generate presigned URL for {bucket}/{key}: {e}")
            raise
    
    def get_object(self, bucket: str, key: str, local_path: str) -> str:
        """
        Download an object from MinIO
        
        Args:
            bucket: Bucket name
            key: Object key
            local_path: Local path to save file
            
        Returns:
            Local file path
        """
        try:
            self.client.fget_object(bucket, key, local_path)
            logger.info(f"Downloaded {bucket}/{key} to {local_path}")
            return local_path
        except Exception as e:
            logger.error(f"Failed to download {bucket}/{key}: {e}")
            raise
    
    def list_objects(self, bucket: str, prefix: Optional[str] = None):
        """
        List objects in a bucket
        
        Args:
            bucket: Bucket name
            prefix: Optional prefix filter
            
        Returns:
            Generator of object information
        """
        try:
            return self.client.list_objects(bucket, prefix=prefix, recursive=True)
        except Exception as e:
            logger.error(f"Failed to list objects in {bucket}: {e}")
            raise
    
    def delete_object(self, bucket: str, key: str) -> bool:
        """
        Delete an object
        
        Args:
            bucket: Bucket name
            key: Object key
            
        Returns:
            True if successful
        """
        try:
            self.client.remove_object(bucket, key)
            logger.info(f"Deleted {bucket}/{key}")
            return True
        except Exception as e:
            logger.error(f"Failed to delete {bucket}/{key}: {e}")
            return False
    
    def parse_s3_url(self, url: str) -> tuple:
        """
        Parse S3-style URL into bucket and key
        
        Args:
            url: S3 URL (s3://bucket/key or minio://bucket/key)
            
        Returns:
            Tuple of (bucket, key)
        """
        if url.startswith("s3://"):
            url = url[5:]
        elif url.startswith("minio://"):
            url = url[8:]
        else:
            raise ValueError(f"Invalid S3 URL: {url}")
        
        parts = url.split("/", 1)
        if len(parts) != 2:
            raise ValueError(f"Invalid S3 URL format: {url}")
        
        return parts[0], parts[1]
    
    def get_http_url(self, bucket: str, key: str) -> str:
        """
        Get direct HTTP URL (not presigned)
        
        Args:
            bucket: Bucket name
            key: Object key
            
        Returns:
            HTTP URL
        """
        protocol = "https" if self.secure else "http"
        return f"{protocol}://{self.endpoint}/{bucket}/{key}"
    
    def put_object_dir(
        self,
        local_dir: str,
        bucket: Optional[str] = None,
        prefix: str = ""
    ) -> List[str]:
        """
        Upload an entire directory tree to storage
        
        Args:
            local_dir: Path to local directory
            bucket: Bucket name (default: self.default_bucket)
            prefix: Prefix path in bucket
            
        Returns:
            List of S3-style URIs for uploaded files
        """
        bucket = bucket or self.default_bucket
        self.ensure_bucket(bucket)
        
        local_path = Path(local_dir)
        if not local_path.is_dir():
            raise ValueError(f"Not a directory: {local_dir}")
        
        uploaded_uris = []
        
        # Walk directory tree
        for file_path in local_path.rglob('*'):
            if file_path.is_file():
                # Calculate relative path
                rel_path = file_path.relative_to(local_path)
                
                # Construct object key
                object_key = f"{prefix}/{rel_path}".lstrip('/')
                
                # Upload file
                try:
                    self.client.fput_object(bucket, object_key, str(file_path))
                    uri = f"s3://{bucket}/{object_key}"
                    uploaded_uris.append(uri)
                    logger.debug(f"Uploaded {rel_path} → {object_key}")
                except Exception as e:
                    logger.error(f"Failed to upload {file_path}: {e}")
        
        logger.info(f"Uploaded directory {local_dir} to {bucket}/{prefix}: {len(uploaded_uris)} files")
        
        return uploaded_uris


# Global storage client instance
_storage_client = None


def get_storage_client() -> StorageClient:
    """Get or create global storage client instance"""
    global _storage_client
    if _storage_client is None:
        _storage_client = StorageClient()
    return _storage_client

