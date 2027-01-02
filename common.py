import io
import os
from datetime import date

import psycopg2
from minio import Minio
from psycopg2.extras import execute_values

BUCKET = "bronze"


def s3():
    client = Minio(os.environ["MINIO_ENDPOINT"],
                   access_key=os.environ["MINIO_ROOT_USER"],
                   secret_key=os.environ["MINIO_ROOT_PASSWORD"],
                   secure=False)
    if not client.bucket_exists(BUCKET):
        client.make_bucket(BUCKET)
    return client


def put(key, data):
    s3().put_object(BUCKET, key, io.BytesIO(data), len(data))
    print(f"saved s3://{BUCKET}/{key} ({len(data):,} bytes)")


def get(key):
    response = s3().get_object(BUCKET, key)
    try:
        return response.read()
    finally:
        response.close()
        response.release_conn()


def keys(prefix):
    return sorted(o.object_name for o in s3().list_objects(BUCKET, prefix=prefix, recursive=True))


def db():
    return psycopg2.connect(os.environ["DATABASE_URL"])


def sql_type(series):
    kind = series.dtype.kind
    if kind == "b":
        return "boolean"
    if kind in "iu":
        return "bigint"
    if kind == "f":
        return "double precision"
    first = series.dropna()
    if len(first) and isinstance(first.iloc[0], date):
        return "date"
    return "text"


def load_table(df, table):
    """Replace a table with the contents of df (safe to rerun)."""
    cols = ", ".join(f'"{c}" {sql_type(df[c])}' for c in df.columns)
    rows = df.astype(object).where(df.notna(), None).values.tolist()
    with db() as conn, conn.cursor() as cur:
        cur.execute(f"DROP TABLE IF EXISTS {table}; CREATE TABLE {table} ({cols});")
        execute_values(cur, f"INSERT INTO {table} VALUES %s", rows, page_size=1000)
    conn.close()
    print(f"loaded {len(rows):,} rows into {table}")
