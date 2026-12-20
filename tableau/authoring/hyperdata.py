import csv
from pathlib import Path
from tableauhyperapi import (
    Connection,
    CreateMode,
    HyperProcess,
    Inserter,
    SqlType,
    TableDefinition,
    TableName,
    Telemetry,
)

root = Path("data/twbqa")


def types(k):
    if k in ["feature", "model", "band", "delay_group", "util_group"]:
        return "string"
    if k in ["applicants", "defaults", "approved", "review", "exposure", "ead"]:
        return "integer"
    return "real"


def generate():
    root.mkdir(parents=True, exist_ok=True)
    with HyperProcess(
        Telemetry.DO_NOT_SEND_USAGE_DATA_TO_TABLEAU,
        parameters={"log_dir": str(root.resolve())},
    ) as proc:
        for f in Path("tableau/exports").glob("*.csv"):
            with f.open(encoding="utf-8-sig", newline="") as stream:
                rows = list(csv.reader(stream))
            name = TableName("Extract", "Extract")
            columns = [
                TableDefinition.Column(
                    k,
                    dict(
                        real=SqlType.double(),
                        integer=SqlType.big_int(),
                        string=SqlType.text(),
                    )[types(k)],
                )
                for k in rows[0]
            ]
            data = [
                [
                    dict(real=float, integer=int, string=str)[types(k)](v)
                    if v
                    else None
                    for k, v in zip(rows[0], r)
                ]
                for r in rows[1:]
            ]
            with Connection(
                proc.endpoint,
                str((root / (f.stem + ".hyper")).resolve()),
                CreateMode.CREATE_AND_REPLACE,
            ) as db:
                db.catalog.create_schema("Extract")
                t = TableDefinition(name, columns)
                db.catalog.create_table(t)
                with Inserter(db, t) as insert:
                    insert.add_rows(data)
                    insert.execute()
                assert (
                    db.execute_list_query('SELECT * FROM "Extract"."Extract"') == data
                )
            print(f.stem, len(data))


if __name__ == "__main__":
    generate()
