from datetime import datetime, timezone as datetime_timezone

from django.db import connection
from django.utils import timezone
from django.utils.dateparse import parse_datetime


def database_now(using="default"):
    """Read the database clock for deadline-sensitive decisions."""
    conn = connection if using == "default" else None
    if conn is None:
        from django.db import connections
        conn = connections[using]
    sql = "SELECT clock_timestamp()" if conn.vendor == "postgresql" else "SELECT CURRENT_TIMESTAMP"
    with conn.cursor() as cursor:
        cursor.execute(sql)
        value = cursor.fetchone()[0]
    if isinstance(value, str):
        value = parse_datetime(value.replace(" ", "T", 1))
    if not isinstance(value, datetime):
        value = timezone.now()
    if timezone.is_naive(value):
        value = value.replace(tzinfo=datetime_timezone.utc)
    return value.astimezone(datetime_timezone.utc)
