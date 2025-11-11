import boto3
from typing import Optional, Dict, Any
from .interfaces import IMetadataRepository
from core.config import AWS_REGION, LOCALSTACK, DDB_TABLE
_session = boto3.session.Session(region_name=AWS_REGION)
import os

def _resource(service):
    if LOCALSTACK:
        endpoint = os.getenv('LOCALSTACK_ENDPOINT','http://host.docker.internal:4566')
        return _session.resource(service, endpoint_url=endpoint)
    return _session.resource(service)
class DynamoRepository(IMetadataRepository):
    def __init__(self, table_name: str = DDB_TABLE):
        self.table_name = table_name
        self._dynamodb = _resource("dynamodb")
        self.table = self._dynamodb.Table(table_name)
    def put_item(self, item: Dict[str, Any]):
        self.table.put_item(Item=item)
    def get_item(self, image_id: str) -> Optional[Dict[str, Any]]:
        r = self.table.get_item(Key={"image_id": image_id})
        return r.get("Item")
    def delete_item(self, image_id: str):
        self.table.delete_item(Key={"image_id": image_id})
    def query_by_user(self, user_id: str, limit: int, start_key: Optional[dict]):
        # simplified, real implementation should use query
        r = self.table.scan()
        return {"items": [i for i in r.get("Items", []) if i.get("user_id")==user_id], "last_evaluated_key": None}
    def scan_by_tag(self, tag: str, limit: int, start_key: Optional[dict]):
        r = self.table.scan()
        return {"items": [i for i in r.get("Items", []) if tag in i.get("tags", [])], "last_evaluated_key": None}
