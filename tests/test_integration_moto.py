import base64, os, pytest
from moto import mock_aws
from src.repositories.s3_repository import S3Repository, _client as s3_client_factory
from src.repositories.dynamo_repository import DynamoRepository, _resource as ddb_resource_factory
from src.services.image_service import ImageService
os.environ["AWS_REGION"] = "us-east-1"
os.environ["S3_BUCKET"] = "images-bucket"
os.environ["DDB_TABLE"] = "images-table"
os.environ["LOCALSTACK"] = "0"
@pytest.fixture(autouse=True)
def aws_env():
    with mock_aws():
        s3 = s3_client_factory("s3")
        s3.create_bucket(Bucket=os.environ["S3_BUCKET"])
        ddb = ddb_resource_factory("dynamodb")
        ddb.create_table(
            TableName=os.environ["DDB_TABLE"],
            BillingMode="PAY_PER_REQUEST",
            AttributeDefinitions=[
                {"AttributeName": "image_id", "AttributeType": "S"},
                {"AttributeName": "user_id", "AttributeType": "S"},
            ],
            KeySchema=[{"AttributeName": "image_id", "KeyType": "HASH"}],
            GlobalSecondaryIndexes=[
                {
                    "IndexName": "user_id-index",
                    "KeySchema": [{"AttributeName": "user_id", "KeyType": "HASH"}],
                    "Projection": {"ProjectionType": "ALL"},
                    "ProvisionedThroughput": {"ReadCapacityUnits": 1, "WriteCapacityUnits": 1},
                }
            ],
        )
        yield
def test_end_to_end_with_repositories():
    svc = ImageService(S3Repository(), DynamoRepository())
    payload = base64.b64encode(b"bytes").decode("utf-8")
    item = svc.upload("u1","t.png","image/png",payload,["x"],"req-1")
    got = svc.get(item["image_id"])
    assert got and got["download_url"]
    listed = svc.list_by_user("u1")
    assert len(listed["items"]) == 1
    assert svc.delete(item["image_id"]) is True
