"""Cloud storage backend (AWS S3, Azure Blob, GCS)."""

import logging
import os
import json
from typing import Dict, List, Any, Optional

logger = logging.getLogger(__name__)


class CloudStorage:
    """Multi-cloud storage backend."""

    def __init__(self):
        """Initialize cloud storage."""
        self.cloud_provider = os.getenv('CLOUD_STORAGE_PROVIDER', 'aws')
        self.bucket = os.getenv('CLOUD_STORAGE_BUCKET')
        self.client = None
        
        if not self.bucket:
            logger.warning("Cloud storage bucket not configured")
            self.available = False
        else:
            self.available = True
            self._initialize_client()

    def _initialize_client(self):
        """Initialize cloud storage client."""
        try:
            if self.cloud_provider == 'aws':
                import boto3
                self.client = boto3.client('s3')
                logger.info("AWS S3 client initialized")
            elif self.cloud_provider == 'azure':
                from azure.storage.blob import BlobServiceClient
                conn_string = os.getenv('AZURE_STORAGE_CONNECTION_STRING')
                self.client = BlobServiceClient.from_connection_string(conn_string)
                logger.info("Azure Blob Storage client initialized")
            elif self.cloud_provider == 'gcs':
                from google.cloud import storage
                self.client = storage.Client()
                logger.info("Google Cloud Storage client initialized")
        except Exception as e:
            logger.error(f"Failed to initialize cloud storage: {str(e)}")
            self.available = False

    def store(self, key: str, value: Any) -> str:
        """Store data in cloud.
        
        Args:
            key: Storage key
            value: Data to store
        
        Returns:
            Cloud path/URI
        """
        if not self.available:
            raise Exception("Cloud storage not available")
        
        try:
            data = json.dumps(value)
            
            if self.cloud_provider == 'aws':
                self.client.put_object(
                    Bucket=self.bucket,
                    Key=f"{key}.json",
                    Body=data.encode('utf-8'),
                    ContentType='application/json'
                )
                uri = f"s3://{self.bucket}/{key}.json"
            elif self.cloud_provider == 'azure':
                container_client = self.client.get_container_client(self.bucket)
                container_client.upload_blob(name=f"{key}.json", data=data.encode('utf-8'), overwrite=True)
                uri = f"https://{self.client.account_name}.blob.core.windows.net/{self.bucket}/{key}.json"
            elif self.cloud_provider == 'gcs':
                bucket = self.client.bucket(self.bucket)
                blob = bucket.blob(f"{key}.json")
                blob.upload_from_string(data, content_type='application/json')
                uri = f"gs://{self.bucket}/{key}.json"
            else:
                raise Exception(f"Unknown cloud provider: {self.cloud_provider}")
            
            logger.info(f"Data stored in cloud ({self.cloud_provider}): {key}")
            return uri
        except Exception as e:
            logger.error(f"Failed to store in cloud: {str(e)}")
            raise

    def retrieve(self, key: str) -> Optional[Any]:
        """Retrieve data from cloud.
        
        Args:
            key: Storage key
        
        Returns:
            Retrieved data or None
        """
        if not self.available:
            return None
        
        try:
            if self.cloud_provider == 'aws':
                response = self.client.get_object(Bucket=self.bucket, Key=f"{key}.json")
                data = response['Body'].read().decode('utf-8')
            elif self.cloud_provider == 'azure':
                container_client = self.client.get_container_client(self.bucket)
                blob_client = container_client.get_blob_client(f"{key}.json")
                data = blob_client.download_blob().readall().decode('utf-8')
            elif self.cloud_provider == 'gcs':
                bucket = self.client.bucket(self.bucket)
                blob = bucket.blob(f"{key}.json")
                data = blob.download_as_string().decode('utf-8')
            else:
                return None
            
            logger.info(f"Data retrieved from cloud ({self.cloud_provider}): {key}")
            return json.loads(data)
        except Exception as e:
            logger.error(f"Failed to retrieve from cloud: {str(e)}")
            return None

    def delete(self, key: str) -> bool:
        """Delete data from cloud.
        
        Args:
            key: Storage key
        
        Returns:
            Success status
        """
        if not self.available:
            return False
        
        try:
            if self.cloud_provider == 'aws':
                self.client.delete_object(Bucket=self.bucket, Key=f"{key}.json")
            elif self.cloud_provider == 'azure':
                container_client = self.client.get_container_client(self.bucket)
                container_client.delete_blob(f"{key}.json")
            elif self.cloud_provider == 'gcs':
                bucket = self.client.bucket(self.bucket)
                blob = bucket.blob(f"{key}.json")
                blob.delete()
            else:
                return False
            
            logger.info(f"Data deleted from cloud ({self.cloud_provider}): {key}")
            return True
        except Exception as e:
            logger.error(f"Failed to delete from cloud: {str(e)}")
            return False

    def list_keys(self) -> List[str]:
        """List all keys in cloud storage."""
        if not self.available:
            return []
        
        try:
            keys = []
            
            if self.cloud_provider == 'aws':
                response = self.client.list_objects_v2(Bucket=self.bucket)
                for obj in response.get('Contents', []):
                    key = obj['Key'].replace('.json', '')
                    keys.append(key)
            elif self.cloud_provider == 'azure':
                container_client = self.client.get_container_client(self.bucket)
                for blob in container_client.list_blobs():
                    key = blob.name.replace('.json', '')
                    keys.append(key)
            elif self.cloud_provider == 'gcs':
                bucket = self.client.bucket(self.bucket)
                for blob in bucket.list_blobs():
                    key = blob.name.replace('.json', '')
                    keys.append(key)
            
            logger.info(f"Listed {len(keys)} keys from cloud storage")
            return keys
        except Exception as e:
            logger.error(f"Failed to list keys from cloud: {str(e)}")
            return []
