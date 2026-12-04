from functools import lru_cache

import boto3

from app.config import settings


@lru_cache
def _table(name: str, region: str):
    # Lazy: só conecta na primeira consulta. As credenciais vêm do ambiente (AWS_ACCESS_KEY_ID...).
    return boto3.resource("dynamodb", region_name=region).Table(name)


def get_table():
    return _table(settings.results_table, settings.aws_region)
