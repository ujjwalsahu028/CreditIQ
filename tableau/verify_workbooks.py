"""Check released Tableau packages offline. Install tableauhyperapi==0.0.27579."""

import csv
import hashlib
import io
import math
import tempfile
from pathlib import Path
import zipfile
import xml.etree.ElementTree as ET

from tableauhyperapi import HyperProcess, Telemetry, Connection

BASE = Path(__file__).resolve().parent
SPECS = {
    "Executive_Portfolio": (
        12,
        3,
        ["credit_portfolio", "risk_segments", "behavior_segments"],
    ),
    "Model_Intelligence": (
        7,
        1,
        [
            "model_performance",
            "score_distribution",
            "calibration_data",
            "feature_importance",
            "monitoring_summary",
        ],
    ),
    "Lending_Decisions": (12, 5, ["calibration_data", "lending_scenarios"]),
}


def verify(book, spec, endpoint, tmp):
    count, controls, names = spec
    with zipfile.ZipFile(book) as archive:
        members = (
            {book.stem + ".twb"}
            | {f"Data/{n}.csv" for n in names}
            | {f"Data/Extracts/{n}.hyper" for n in names}
        )
        assert (
            archive.testzip() is None
            and set(archive.namelist()) == members
            and len(archive.namelist()) == len(members)
        )
        doc = ET.fromstring(archive.read(book.stem + ".twb"))
        assert doc.tag == "workbook" and len(doc.findall("./dashboards/dashboard")) == 1
        sources = doc.findall("./datasources/datasource")
        assert len(sources) == len(names) + 1
        parameters = {c.get("name") for c in sources[0].findall("./column")}
        assert len(parameters) == controls
        for ds, n in zip(sources[1:], names):
            connection = ds.find(
                "./connection/named-connections/named-connection/connection"
            )
            assert (
                connection.get("directory") == "Data"
                and connection.get("filename") == n + ".csv"
            )
            data = archive.read("Data/" + n + ".csv")
            assert data == (BASE / "exports" / (n + ".csv")).read_bytes()
            rows = list(csv.reader(io.StringIO(data.decode())))
            path = ds.find("./extract/connection").get("dbname")
            assert path == f"Data/Extracts/{n}.hyper"
            file = tmp / (n + ".hyper")
            file.write_bytes(archive.read(path))
            with Connection(endpoint, str(file)) as db:
                tables = db.catalog.get_table_names("Extract")
                assert len(tables) == 1 and str(tables[0]) == '"Extract"."Extract"'
                assert [
                    c.name.unescaped
                    for c in db.catalog.get_table_definition(tables[0]).columns
                ] == rows[0]
                values = db.execute_list_query('SELECT * FROM "Extract"."Extract"')
                assert len(values) == len(rows) - 1
                for actual, expected in zip(values, rows[1:]):
                    for a, b in zip(actual, expected):
                        if a is None:
                            assert b == ""
                        elif isinstance(a, str):
                            assert a == b
                        else:
                            assert math.isclose(float(a), float(b), rel_tol=1e-13)
        sheets = doc.findall("./worksheets/worksheet")
        sheet_names = {w.get("name") for w in sheets}
        assert len(sheets) == len(sheet_names) == count
        for w in sheets:
            view = w.find("./table/view")
            assert w.find("./table/panes/pane/mark") is not None
            for dep in view.findall("datasource-dependencies"):
                source = doc.find(
                    "./datasources/datasource[@name='%s']" % dep.get("datasource")
                )
                fields = {c.get("name") for c in source.findall("column")}
                assert all(
                    inst.get("column") in fields
                    for inst in dep.findall("column-instance")
                )
        dash = doc.find("./dashboards/dashboard")
        assert (
            dash.find("size").get("maxwidth") == "1360"
            and dash.find("size").get("maxheight") == "900"
        )
        for layout in [dash, dash.find("./devicelayouts/devicelayout[@name='Phone']")]:
            zones = layout.findall("zones/zone")
            assert len({z.get("id") for z in zones}) == len(zones)
            assert {z.get("name") for z in zones if z.get("name")} == sheet_names
            assert {
                z.get("param") for z in zones if z.get("type-v2") == "paramctrl"
            } == {"[Parameters]." + p for p in parameters}
            for z in zones:
                for start, length in [("x", "w"), ("y", "h")]:
                    assert int(z.get(length)) > 0 and 0 <= int(z.get(start)) < 100000
                    assert int(z.get(start)) + int(z.get(length)) <= 100001
        print(
            book.name,
            count,
            "sheets",
            controls,
            "parameters",
            hashlib.sha256(book.read_bytes()).hexdigest(),
        )


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run without -O")
    with tempfile.TemporaryDirectory() as folder:
        with HyperProcess(
            Telemetry.DO_NOT_SEND_USAGE_DATA_TO_TABLEAU, parameters={"log_dir": folder}
        ) as server:
            for key, spec in SPECS.items():
                verify(
                    BASE / "workbooks" / ("CreditIQ_" + key + ".twbx"),
                    spec,
                    server.endpoint,
                    Path(folder),
                )
