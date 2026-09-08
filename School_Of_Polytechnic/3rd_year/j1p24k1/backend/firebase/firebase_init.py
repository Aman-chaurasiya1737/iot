"""
Firebase Admin SDK Initialization
===================================
Initializes Firebase Admin SDK with service account credentials.
Provides access to Firestore, Auth, and Storage clients.
"""

import logging
import firebase_admin
from firebase_admin import credentials, firestore, auth, storage
from backend.config import settings

logger = logging.getLogger(__name__)

# Module-level references
_app = None
_db = None
_auth = None
_bucket = None


def initialize_firebase() -> None:
    """
    Initialize Firebase Admin SDK.

    Must be called once at application startup.
    Requires a valid service account key file.
    """
    global _app, _db, _auth, _bucket

    if _app is not None:
        logger.info("Firebase already initialized")
        return

    try:
        cred = credentials.Certificate(settings.FIREBASE_CREDENTIALS_PATH)
        _app = firebase_admin.initialize_app(
            cred,
            {
                "storageBucket": settings.FIREBASE_STORAGE_BUCKET,
            },
        )
        _db = firestore.client()
        _bucket = storage.bucket()

        logger.info("Firebase Admin SDK initialized successfully")
        logger.info(f"Project: {_app.project_id}")

    except FileNotFoundError:
        logger.error(
            f"Firebase credentials file not found: "
            f"{settings.FIREBASE_CREDENTIALS_PATH}\n"
            f"Download it from Firebase Console → Project Settings → "
            f"Service Accounts → Generate New Private Key"
        )
        raise
    except Exception as e:
        logger.error(f"Failed to initialize Firebase: {e}")
        raise


def get_firestore():
    """Get the Firestore client instance."""
    if _db is None:
        raise RuntimeError("Firebase not initialized. Call initialize_firebase() first.")
    return _db


def get_auth():
    """Get the Firebase Auth module."""
    return auth


def get_storage_bucket():
    """Get the Firebase Storage bucket."""
    if _bucket is None:
        raise RuntimeError("Firebase not initialized. Call initialize_firebase() first.")
    return _bucket
