import json
from typing import Annotated, Any

from boto3.dynamodb.conditions import Key
from botocore.exceptions import BotoCoreError, ClientError
from fastapi import APIRouter, Depends, HTTPException, Path, Query
from opentelemetry import trace

from app.config import settings
from app.db import get_table

router = APIRouter(prefix="/api/v1")
tracer = trace.get_tracer(__name__)

Source = Annotated[str, Path(pattern=r"^[A-Za-z0-9_.-]{1,64}$")]
Table = Annotated[Any, Depends(get_table)]


def _parse_payload(raw: str):
    try:
        return json.loads(raw)
    except (TypeError, ValueError):
        return raw


@router.get("/results/{source}")
def list_results(
    source: Source,
    table: Table,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
):
    """Últimos resultados de uma fonte, do mais novo para o mais antigo."""
    try:
        # Se a consulta falhar, o span registra a exceção e fica com status de erro.
        with tracer.start_as_current_span(
            f"Query {settings.results_table}",
            kind=trace.SpanKind.CLIENT,
            attributes={
                "db.system.name": "aws.dynamodb",
                "db.operation.name": "Query",
                "db.collection.name": settings.results_table,
            },
        ) as span:
            response = table.query(
                KeyConditionExpression=Key("pk").eq(f"SOURCE#{source}"),
                ScanIndexForward=False,
                Limit=limit,
            )
            span.set_attribute("db.response.returned_rows", len(response["Items"]))
    except (BotoCoreError, ClientError) as exc:
        raise HTTPException(status_code=502, detail="falha ao consultar o DynamoDB") from exc

    items = [
        {
            "collected_at": item["sk"],
            "s3_key": item.get("s3_key"),
            "payload": _parse_payload(item.get("payload")),
        }
        for item in response["Items"]
    ]
    return {"source": source, "count": len(items), "items": items}
