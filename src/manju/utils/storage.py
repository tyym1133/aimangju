import logging

import oss2

from manju.config import settings

logger = logging.getLogger(__name__)


def get_oss_bucket() -> oss2.Bucket:
    auth = oss2.Auth(settings.oss_access_key_id, settings.oss_access_key_secret)
    return oss2.Bucket(auth, settings.oss_endpoint, settings.oss_bucket_name)


def upload_file(local_path: str, oss_key: str) -> str:
    """Upload a file to OSS and return the public URL."""
    bucket = get_oss_bucket()
    bucket.put_object_from_file(oss_key, local_path)
    url = f"{settings.oss_endpoint.replace('https://', f'https://{settings.oss_bucket_name}.')}/{oss_key}"
    logger.info(f"Uploaded {local_path} -> {url}")
    return url
