"""Google Drive storage connector."""

import logging
import os
import json
from typing import Dict, List, Any, Optional

logger = logging.getLogger(__name__)


class GoogleDriveConnector:
    """Google Drive storage backend."""

    def __init__(self):
        """Initialize Google Drive connector."""
        self.credentials_path = os.getenv('GOOGLE_DRIVE_CREDENTIALS')
        self.folder_id = os.getenv('GOOGLE_DRIVE_FOLDER_ID')
        self.service = None
        
        if not self.credentials_path or not os.path.exists(self.credentials_path):
            logger.warning("Google Drive credentials not configured")
            self.available = False
        else:
            self.available = True
            self._initialize_service()

    def _initialize_service(self):
        """Initialize Google Drive API service."""
        try:
            from google.oauth2.service_account import Credentials
            from googleapiclient.discovery import build
            
            credentials = Credentials.from_service_account_file(
                self.credentials_path,
                scopes=['https://www.googleapis.com/auth/drive']
            )
            self.service = build('drive', 'v3', credentials=credentials)
            logger.info("Google Drive service initialized")
        except Exception as e:
            logger.error(f"Failed to initialize Google Drive: {str(e)}")
            self.available = False

    def store(self, key: str, value: Any) -> str:
        """Store data in Google Drive.
        
        Args:
            key: Storage key (used as filename)
            value: Data to store
        
        Returns:
            File ID
        """
        if not self.available:
            raise Exception("Google Drive not available")
        
        try:
            file_content = json.dumps(value)
            
            file_metadata = {
                'name': f"{key}.json",
                'parents': [self.folder_id] if self.folder_id else []
            }
            
            from googleapiclient.http import MediaInMemoryUpload
            media = MediaInMemoryUpload(file_content.encode('utf-8'), mimetype='application/json')
            
            # Check if file exists and update or create
            existing = self._find_file(key)
            if existing:
                file_id = existing['id']
                self.service.files().update(
                    fileId=file_id,
                    media_body=media
                ).execute()
                logger.info(f"Updated file in Google Drive: {key}")
            else:
                file = self.service.files().create(
                    body=file_metadata,
                    media_body=media,
                    fields='id'
                ).execute()
                file_id = file.get('id')
                logger.info(f"Created file in Google Drive: {key} ({file_id})")
            
            return file_id
        except Exception as e:
            logger.error(f"Failed to store in Google Drive: {str(e)}")
            raise

    def retrieve(self, key: str) -> Optional[Any]:
        """Retrieve data from Google Drive.
        
        Args:
            key: Storage key
        
        Returns:
            Retrieved data or None
        """
        if not self.available:
            return None
        
        try:
            file_id = self._find_file(key)
            if not file_id:
                return None
            
            file_id = file_id['id']
            
            from googleapiclient.http import MediaIoBaseDownload
            import io
            
            request = self.service.files().get_media(fileId=file_id)
            file_handle = io.BytesIO()
            downloader = MediaIoBaseDownload(file_handle, request)
            
            done = False
            while not done:
                status, done = downloader.next_chunk()
            
            file_handle.seek(0)
            content = file_handle.read().decode('utf-8')
            
            logger.info(f"Retrieved file from Google Drive: {key}")
            return json.loads(content)
        except Exception as e:
            logger.error(f"Failed to retrieve from Google Drive: {str(e)}")
            return None

    def delete(self, key: str) -> bool:
        """Delete data from Google Drive.
        
        Args:
            key: Storage key
        
        Returns:
            Success status
        """
        if not self.available:
            return False
        
        try:
            file_id = self._find_file(key)
            if not file_id:
                return False
            
            self.service.files().delete(fileId=file_id['id']).execute()
            logger.info(f"Deleted file from Google Drive: {key}")
            return True
        except Exception as e:
            logger.error(f"Failed to delete from Google Drive: {str(e)}")
            return False

    def list_keys(self) -> List[str]:
        """List all keys in Google Drive."""
        if not self.available:
            return []
        
        try:
            query = "trashed=false and mimeType='application/json'"
            if self.folder_id:
                query += f" and '{self.folder_id}' in parents"
            
            results = self.service.files().list(
                q=query,
                spaces='drive',
                fields='files(name, id)',
                pageSize=1000
            ).execute()
            
            files = results.get('files', [])
            keys = [f['name'].replace('.json', '') for f in files]
            
            logger.info(f"Listed {len(keys)} keys from Google Drive")
            return keys
        except Exception as e:
            logger.error(f"Failed to list keys from Google Drive: {str(e)}")
            return []

    def _find_file(self, key: str) -> Optional[Dict[str, Any]]:
        """Find file by key name."""
        try:
            query = f"name='{key}.json' and trashed=false"
            if self.folder_id:
                query += f" and '{self.folder_id}' in parents"
            
            results = self.service.files().list(
                q=query,
                spaces='drive',
                fields='files(id)',
                pageSize=1
            ).execute()
            
            files = results.get('files', [])
            return files[0] if files else None
        except Exception as e:
            logger.error(f"Failed to find file: {str(e)}")
            return None
