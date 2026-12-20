"""Offline workbook authoring. Stage builds under data/twbqa for local Tableau QA."""

import csv
from pathlib import Path
from copy import deepcopy
from xml.etree import ElementTree as ET
from zipfile import ZipFile, ZIP_DEFLATED

root = Path("data/twbqa")
exports = Path("tableau/exports")
NAVY = "#0B1930"
CARD = "#142944"
WHITE = "#F5FAFF"
GRAY = "#BDD0E7"
BLUE = "#69B5FF"
TEAL = "#45D5BC"
GOLD = "#FFC278"
PCT = "p0.00%"
INT = "n#,##0"
FMT = "n0.0000"


def tag(parent, node, **props):
    return ET.SubElement(
        parent, node, {k.replace("_", "-"): str(v) for k, v in props.items()}
    )


def text(parent, value, size=11, color=WHITE, bold=True):
    t = tag(parent, "formatted-text")
    tag(
        t,
        "run",
        fontname="Tableau Book",
        fontsize=size,
        fontcolor=color,
        bold=str(bold).lower(),
    ).text = value


def style(parent, element, **props):
    rule = tag(parent, "style-rule", element=element)
    for k, v in props.items():
        tag(rule, "format", attr=k.replace("_", "-"), value=v)


def kind(k):
    if k in ["feature", "model", "band", "delay_group", "util_group"]:
        return "string"
    if k in ["applicants", "defaults", "approved", "review", "exposure", "ead"]:
        return "integer"
    return "real"


def start(name, title, desc):
    global doc, sources, sheets, params, fields, files, positions, book, heading, pcols
    book = name
    heading = title
    positions = []
    files = {}
    fields = {}
    pcols = {}
    doc = ET.Element(
        "workbook",
        {
            "original-version": "18.1",
            "version": "18.1",
            "source-platform": "win",
            "source-build": "0.0.0 (0000.0.0.0)",
            "xmlns:user": "http://www.tableausoftware.com/xml/user",
        },
    )
    tag(doc, "document-format-change-manifest")
    sources = tag(doc, "datasources")
    params = tag(
        sources,
        "datasource",
        name="Parameters",
        caption="Parameters",
        inline="true",
        hasconnection="false",
        version="18.1",
    )
    sheets = tag(doc, "worksheets")
    label("CREDITIQ    /    " + title, 0, 0, 1360, 50, 20, WHITE, NAVY)
    label(desc, 0, 50, 1360, 34, 11, GRAY, NAVY)


def source(s, name):
    files[s] = name
    ds = tag(
        sources,
        "datasource",
        inline="true",
        version="18.1",
        name=s,
        caption=name.replace("_", " ").title(),
    )
    c = tag(ds, "connection", **{"class": "federated"})
    nc = tag(
        tag(c, "named-connections"),
        "named-connection",
        caption=name,
        name="textscan." + s,
    )
    tag(
        nc,
        "connection",
        directory="Data",
        filename=name + ".csv",
        separator=",",
        header="yes",
        **{"class": "textscan"},
    )
    rel = tag(
        c,
        "relation",
        connection="textscan." + s,
        name=name + ".csv",
        table="[" + name + "#csv]",
        type="table",
    )
    cols = tag(rel, "columns", header="yes", separator=",", character_set="UTF-8")
    maps = tag(c, "cols")
    fields[s] = {}
    with (exports / (name + ".csv")).open() as f:
        header = next(csv.reader(f))
    for i, k in enumerate(header):
        typ = kind(k)
        tag(cols, "column", datatype=typ, name=k, ordinal=i)
        tag(maps, "map", key=f"[{k}]", value=f"[{name}#csv].[{k}]")
        field(s, k, typ=typ, fmt=INT if typ == "integer" else "")
    return ds


def field(s, k, expr=None, fmt="", typ="real", dim=False, caption=None):
    dim = dim or typ == "string"
    ds = sources.find(f"datasource[@name='{s}']")
    col = tag(
        ds,
        "column",
        name=f"[{k}]",
        datatype=typ,
        role="dimension" if dim else "measure",
        type="nominal" if dim else "quantitative",
    )
    if fmt:
        col.set("default-format", fmt)
    caption = caption or {
        "util_group": "Usage",
        "delay_group": "Delay",
        "band": "Band",
        "model": "Model",
        "applicants": "Clients",
        "feature": "Predictor",
        "mean_abs_shap": "Mean |SHAP|",
        "MetricValue": "Metric",
        "ExposureNT": "NT$",
        "ScenarioLoss": "NT$",
        "approved": "Approved",
        "review": "Referrals",
    }.get(k)
    if caption:
        col.set("caption", caption)
    if expr:
        tag(col, "calculation", formula=expr, **{"class": "tableau"})
    fields[s][k] = col


def parameter(k, title, default, values=None, lo=0, hi=6024):
    string = isinstance(default, str)

    def fmt(v):
        return '"' + v + '"' if string else str(v)

    col = tag(
        params,
        "column",
        name=f"[{k}]",
        caption=title,
        datatype="string" if string else "integer",
        role="measure",
        type="nominal" if string else "quantitative",
        param_domain_type="list" if values else "range",
        value=fmt(default),
    )
    tag(col, "calculation", formula=fmt(default), **{"class": "tableau"})
    if values:
        members = tag(col, "members")
        for v in values:
            tag(members, "member", value=fmt(v))
    else:
        tag(col, "range", min=lo, max=hi, granularity="1")
    pcols[k] = col


def label(txt, x, y, w, h, size=11, fg=WHITE, bg=CARD):
    positions.append(("text", txt, (x, y, w, h), size, fg, bg))


def control(k, x, y, w):
    positions.append(("paramctrl", k, (x, y, w, 66), 0, WHITE, CARD))


def sheet(
    s,
    name,
    rect,
    rows="",
    cols="",
    value="",
    mark="Bar",
    color=TEAL,
    hue="",
    extra="",
    big=False,
    filterby="",
    tip="",
    fontsize=11,
):
    x, y, w, h = rect
    label(name, x, y, w, 34, 11, color if color != WHITE else GRAY)
    positions.append(("sheet", name, (x, y + 34, w, h - 34), 0, WHITE, CARD))
    table = tag(tag(sheets, "worksheet", name=name), "table")
    view = tag(table, "view")
    sr = tag(view, "datasources")
    tag(sr, "datasource", name=s, caption=files[s].replace("_", " ").title())
    if pcols:
        tag(sr, "datasource", name="Parameters", caption="Parameters")
        pd = tag(view, "datasource-dependencies", datasource="Parameters")
        for p in pcols.values():
            pd.append(deepcopy(p))
    dd = tag(view, "datasource-dependencies", datasource=s)
    for c in fields[s].values():
        dd.append(deepcopy(c))
    refs = {}
    for k in dict.fromkeys(
        (
            rows + " " + cols + " " + value + " " + hue + " " + extra + " " + filterby
        ).split()
    ):
        col = fields[s][k]
        dim = col.get("role") == "dimension"
        agg = (
            "None" if dim else "User" if col.find("calculation") is not None else "Sum"
        )
        prefix = "usr" if agg == "User" else agg.lower()
        inst = f"[{prefix}:{k}:{'nk' if dim else 'qk'}]"
        refs[k] = f"[{s}]." + inst
        tag(
            dd,
            "column-instance",
            name=inst,
            column=f"[{k}]",
            derivation=agg,
            pivot="key",
            type=col.get("type"),
        )
    if filterby:
        filt = tag(view, "filter", column=refs[filterby], **{"class": "categorical"})
        tag(
            filt,
            "groupfilter",
            function="member",
            level=refs[filterby].split("].", 1)[1],
            member="true",
        )
    tag(view, "aggregation", value="true")
    st = tag(table, "style")
    style(st, "worksheet", background_color=CARD)
    for part in ["header", "axis", "label"]:
        style(st, part, color="#142944" if part != "label" else WHITE, font_size=10)
    style(st, "gridline", line_visibility="off")

    style(
        st,
        "cell",
        background_color=CARD if big else "#F2F7FA",
        color=WHITE if big else CARD,
    )
    pane = tag(
        tag(table, "panes"),
        "pane",
        selection_relaxation_option="selection-relaxation-allow",
    )
    tag(tag(pane, "view"), "breakdown", value="auto")
    tag(pane, "mark", **{"class": mark})
    enc = tag(pane, "encodings")
    if hue:
        tag(enc, "color", column=refs[hue])
    for k in value.split():
        tag(enc, "text", column=refs[k])
    for k in extra.split():
        tag(enc, "lod", column=refs[k])

    def token(k):
        return "<" + refs[k] + ">"

    if tip:
        for k in refs:
            tip = tip.replace("{" + k + "}", token(k))
        text(tag(pane, "customized-tooltip"), tip, 10, "#142944", False)
    if value:
        text(
            tag(pane, "customized-label"),
            "    ".join(token(k) for k in value.split()),
            23 if big else fontsize,
            color if big else NAVY,
        )
    pst = tag(pane, "style")
    style(
        pst,
        "mark",
        color=color,
        mark_labels_show="true" if value else "false",
        mark_labels_cull="true",
    )
    for key, shelf in [("rows", rows), ("cols", cols)]:
        tag(table, key).text = " / ".join(refs[k] for k in shelf.split())


def finish():
    if not pcols:
        sources.remove(params)
    for s, name in files.items():
        ds = sources.find(f"datasource[@name='{s}']")
        ext = tag(ds, "extract", enabled="true", units="records", count="-1")
        hc = tag(
            ext,
            "connection",
            dbname="Data/Extracts/" + name + ".hyper",
            schema="Extract",
            access_mode="readonly",
            authentication="auth-none",
            default_settings="yes",
            **{"class": "hyper"},
        )
        tag(hc, "relation", name="Extract", table="[Extract].[Extract]", type="table")
    dash = tag(tag(doc, "dashboards"), "dashboard", name=heading)
    style(tag(dash, "style"), "dashboard", background_color=NAVY)
    label(
        "UCI 350    /    I. Yeh (2009)    •    CC BY 4.0    /    Derived test aggregates    •    Historical demonstration only    /    Reset: File → Revert",
        0,
        865,
        1360,
        35,
        9,
        GRAY,
        NAVY,
    )

    def layout(parent, phone):
        width = 420 if phone else 1360
        height = (
            sum(
                max(r[3], 72 if t == "text" and len(n) > 45 else 0) + 6
                for t, n, r, *_ in positions
            )
            if phone
            else 900
        )
        tag(
            parent,
            "size",
            sizing_mode="fixed",
            maxheight=height,
            minheight=height,
            maxwidth=width,
            minwidth=width,
        )
        zones = tag(parent, "zones")
        top = 0
        for i, (kind, name, (x, y, w, h), sz, fg, bg) in enumerate(positions, 1):
            if phone:
                x, y, w, h = (
                    0,
                    top,
                    width,
                    max(h, 72 if kind == "text" and len(name) > 45 else 0),
                )
                top += h + 6
            z = tag(
                zones,
                "zone",
                id=i,
                x=round(x * 100000 / width),
                y=round(y * 100000 / height),
                w=round(w * 100000 / width),
                h=round(h * 100000 / height),
            )
            if kind == "text":
                z.set("type-v2", "text")
                text(z, "   " + name, min(sz, 14) if phone else sz, fg)
            elif kind == "paramctrl":
                z.set("type-v2", "paramctrl")
                z.set("param", "[Parameters].[" + name + "]")
            else:
                z.set("name", name)
                z.set("show-title", "false")
            stylezone = tag(z, "zone-style")
            tag(stylezone, "format", attr="background-color", value=bg)

    layout(dash, False)
    layout(tag(tag(dash, "devicelayouts"), "devicelayout", name="Phone"), True)
    windows = tag(doc, "windows", source_height="900")
    window = tag(windows, "window", name=heading, **{"class": "dashboard"})
    points = tag(window, "viewpoints")
    for ws in sheets:
        tag(tag(points, "viewpoint", name=ws.get("name")), "zoom", type="entire-view")
    tag(window, "active", id=1)
    tag(window, "device-preview")
    ET.indent(doc)
    payload = ET.tostring(doc, encoding="utf-8", xml_declaration=True)
    (root / (book + ".twb")).write_bytes(payload)
    with ZipFile(root / (book + ".twbx"), "w", ZIP_DEFLATED) as z:
        z.writestr(book + ".twb", payload)
        for n in files.values():
            z.write(exports / (n + ".csv"), "Data/" + n + ".csv")
            z.write(root / (n + ".hyper"), "Data/Extracts/" + n + ".hyper")
    print(book, len(sheets))


def executive():
    start(
        "CreditIQ_Executive_Portfolio",
        "Executive credit portfolio",
        "TAIWAN   /   2005     •     Next-month default   /   Fixed cohort KPIs   /   Band selects upper charts   •   Usage and delay select lower charts",
    )
    source("P", "credit_portfolio")
    source("R", "risk_segments")
    source("H", "behavior_segments")
    for s in "PRH":
        field(s, "Observed", "SUM([defaults])/SUM([applicants])", PCT)
        field(s, "Forecast", "SUM([pd_sum])/SUM([applicants])", PCT)
    for i, (title, k) in enumerate(
        [
            ("Evaluated clients", "applicants"),
            ("Observed defaults", "defaults"),
            ("Observed rate", "Observed"),
            ("Mean predicted PD", "Forecast"),
        ]
    ):
        sheet(
            "P",
            title,
            (20 + i * 332, 94, 322, 102),
            value=k,
            mark="Text",
            big=True,
            color=[WHITE, WHITE, TEAL, BLUE][i],
        )
    parameter("Focus", "Risk band", "All", ["All", "A", "B", "C"])
    field(
        "R",
        "Scope",
        '[Parameters].[Focus]="All" OR [Parameters].[Focus]=[band]',
        typ="boolean",
        dim=True,
    )
    field("R", "Volume", "SUM(IF [Scope] THEN [applicants] END)", INT)
    field("R", "Actual", "SUM(IF [Scope] THEN [defaults] END)/[Volume]", PCT)
    field("R", "Predicted", "SUM(IF [Scope] THEN [pd_sum] END)/[Volume]", PCT)
    for i, (title, k) in enumerate(
        [
            ("Clients by risk band", "Volume"),
            ("Observed default rate", "Actual"),
            ("Predicted default rate", "Predicted"),
        ]
    ):
        sheet(
            "R",
            title,
            (20 + 444 * i, 210, 432, 191),
            "band",
            k,
            k,
            color=[BLUE, TEAL, BLUE][i],
            filterby="Scope",
            tip="Band {band}    /    " + title + "  {" + k + "}",
        )
    label(
        "A   < 10%     /     B   10–<30%     /     C   ≥ 30%        •        Bands use calibrated PD",
        20,
        405,
        1318,
        34,
        10,
        GRAY,
        NAVY,
    )
    parameter(
        "Util", "Utilization", "All", ["All", "Through 30%", "30–70%", "Above 70%"]
    )
    parameter(
        "Delay", "Months late", "All", ["All", "0 months", "1 month", "2+ months"]
    )
    control("Focus", 20, 448, 190)
    control("Util", 220, 448, 264)
    control("Delay", 494, 448, 176)
    field(
        "H",
        "Include",
        '([Parameters].[Delay]="All" OR [Parameters].[Delay]=[delay_group]) AND ([Parameters].[Util]="All" OR LEFT([util_group],2)=CASE [Parameters].[Util] WHEN "Through 30%" THEN "01" WHEN "30–70%" THEN "02" ELSE "03" END)',
        typ="boolean",
        dim=True,
    )
    field("H", "Volume", "SUM(IF [Include] THEN [applicants] END)", INT)
    field("H", "Events", "SUM(IF [Include] THEN [defaults] END)", INT)
    field("H", "Rate", "[Events]/[Volume]", PCT)
    sheet(
        "H",
        "Selected clients",
        (680, 448, 320, 78),
        value="Volume",
        mark="Text",
        filterby="Include",
    )
    sheet(
        "H",
        "Selected default rate",
        (1010, 448, 330, 78),
        value="Rate",
        mark="Text",
        filterby="Include",
    )
    sheet(
        "H",
        "Utilization  /  clients",
        (20, 538, 420, 308),
        "util_group",
        "Volume",
        "Volume",
        filterby="Include",
        color=BLUE,
    )
    sheet(
        "H",
        "Repayment delay  /  observed rate",
        (452, 538, 345, 308),
        "delay_group",
        "Rate",
        "Rate",
        filterby="Include",
    )
    sheet(
        "H",
        "Default rate  /  utilization × months late",
        (809, 538, 531, 308),
        "util_group",
        "delay_group",
        "Rate",
        "Square",
        filterby="Include",
        hue="Rate",
        extra="Volume Events",
        tip="{util_group}   /   {delay_group}\n{Events} defaults in {Volume} clients   •   {Rate}",
    )
    finish()


def models():
    start(
        "CreditIQ_Model_Intelligence",
        "Model intelligence",
        "BOOSTING    /    HistGradientBoosting selected by validation Brier loss    •    Forest has higher test AP and F1    /    Classification cutoff 50%",
    )
    for s, n in zip(
        "MDKFG",
        [
            "model_performance",
            "score_distribution",
            "calibration_data",
            "feature_importance",
            "monitoring_summary",
        ],
    ):
        source(s, n)
    parameter(
        "Metric",
        "Ranking metric",
        "ROC-AUC",
        ["ROC-AUC", "Average precision", "Brier", "Precision", "Recall", "F1"],
    )
    control("Metric", 20, 96, 240)
    field(
        "M",
        "F1",
        "IF SUM([recall])=0 THEN 0 ELSE 2*SUM([precision])*SUM([recall])/(SUM([precision])+SUM([recall])) END",
        FMT,
    )
    field(
        "M",
        "MetricValue",
        'CASE [Parameters].[Metric] WHEN "ROC-AUC" THEN SUM([roc_auc]) WHEN "Average precision" THEN SUM([average_precision]) WHEN "Brier" THEN SUM([brier]) WHEN "Precision" THEN SUM([precision]) WHEN "Recall" THEN SUM([recall]) ELSE [F1] END',
        FMT,
    )
    for k in ["roc_auc", "average_precision", "brier", "precision", "recall"]:
        fields["M"][k].set("default-format", FMT)
    label(
        "Brier: lower is better    •    Dummy precision is undefined    •    Select a metric to compare the same 6,024 clients.",
        270,
        96,
        1070,
        66,
        11,
        GRAY,
    )
    sheet(
        "M",
        "Test performance   /   selected metric",
        (20, 174, 430, 218),
        "model",
        "MetricValue",
        "MetricValue",
        color=BLUE,
    )
    sheet(
        "M",
        "ROC-AUC      /      AP      /      Brier",
        (462, 174, 430, 218),
        "model",
        "",
        "roc_auc average_precision brier",
        "Text",
        BLUE,
    )
    sheet(
        "M",
        "Precision      /      Recall      /      F1",
        (904, 174, 436, 218),
        "model",
        "",
        "precision recall F1",
        "Text",
        TEAL,
    )
    for s in ["D", "K"]:
        field(
            s,
            "Interval",
            'IF [lower_pd]>=0.5 THEN "50–100%" ELSE STR(INT(ROUND([lower_pd]*100,0)))+"–<"+STR(INT(ROUND([lower_pd]*100,0))+10)+"%" END',
            typ="string",
        )
    sheet(
        "D",
        "Boosting  /  clients per PD interval",
        (20, 404, 421, 191),
        "Interval",
        "applicants",
        "applicants",
        color=BLUE,
    )
    field("K", "Observed", "SUM([defaults])/SUM([applicants])", PCT)
    field("K", "Predicted", "SUM([pd_sum])/SUM([applicants])", PCT)
    sheet(
        "K",
        "Reliability   /   x predicted   •   y observed",
        (454, 404, 438, 191),
        "Observed",
        "Predicted",
        "",
        "Circle",
        TEAL,
        extra="Interval applicants",
        tip="{Interval}   /   {applicants} clients\nPredicted {Predicted}   •   Observed {Observed}",
    )
    field("G", "Gap", "100*SUM([calibration_gap])", "n0.000")
    sheet(
        "G",
        "Calibration gap   /   percentage points",
        (904, 404, 436, 191),
        "model",
        "Gap",
        "Gap",
        color=GOLD,
    )
    field(
        "F",
        "PredictorName",
        'REPLACE([feature],"_"," ")',
        typ="string",
        caption="Signal",
    )
    fields["F"]["mean_abs_shap"].set("default-format", FMT)
    sheet(
        "F",
        "Boosting   /   mean absolute SHAP   •   underlying margin before calibration",
        (20, 607, 1320, 253),
        "PredictorName",
        "mean_abs_shap",
        "mean_abs_shap",
        color=TEAL,
    )
    finish()


def policy():
    start(
        "CreditIQ_Lending_Decisions",
        "Lending decision simulator",
        "HYPOTHETICAL    /    Test cohort: 6,024 clients    •    Thresholds in %    /    Lowest PD reviewed first    •    Equal cutoffs bypass review",
    )
    source("K", "calibration_data")
    source("L", "lending_scenarios")
    parameter("Low", "Approve below (%)", 20, [10, 20, 30, 40])
    parameter("High", "Decline from (%)", 50, [40, 50])
    parameter("Slots", "Review capacity", 1000)
    parameter("EAD", "EAD (NT$)", 10000, lo=1, hi=1000000)
    parameter("LGD", "LGD (%)", 45, hi=100)
    for i, k in enumerate(pcols):
        control(k, 20 + i * 266, 94, 256)
    approve = "ROUND(100*[lower_pd],0)<[Parameters].[Low]"
    decline = "ROUND(100*[lower_pd],0)>=[Parameters].[High]"
    field("K", "Approved", f"SUM(IF {approve} THEN [applicants] ELSE 0 END)", INT)
    field("K", "Direct", f"SUM(IF {decline} THEN [applicants] ELSE 0 END)", INT)
    field("K", "Queue", "SUM([applicants])-[Approved]-[Direct]", INT)
    field("K", "Reviewed", "MIN([Queue],[Parameters].[Slots])", INT)
    field(
        "K",
        "Overflow",
        f"MAX(0,SUM(IF {approve} OR {decline} THEN 0 ELSE [applicants] END)-[Parameters].[Slots])",
        INT,
    )
    field(
        "K",
        "Declined",
        f"SUM(IF {decline} THEN [applicants] ELSE 0 END)+MAX(0,SUM(IF {approve} OR {decline} THEN 0 ELSE [applicants] END)-[Parameters].[Slots])",
        INT,
    )
    field("K", "Amount", "[Approved]*[Parameters].[EAD]", INT)
    field(
        "K",
        "Loss",
        f"SUM(IF {approve} THEN [pd_sum] ELSE 0 END)*[Parameters].[EAD]*[Parameters].[LGD]/100",
        "n#,##0.00",
    )
    field("K", "Rate", "[Approved]/SUM([applicants])", PCT)
    for i, (k, t, c) in enumerate(
        [
            ("Approved", "Approved", TEAL),
            ("Reviewed", "Manual review", BLUE),
            ("Declined", "Declined", WHITE),
            ("Overflow", "Overflow within declines", GOLD),
        ]
    ):
        sheet(
            "K",
            t,
            (20 + 332 * i, 176, 322, 112),
            value=k,
            mark="Text",
            big=True,
            color=c,
        )
    for i, (k, t, c) in enumerate(
        [
            ("Rate", "Approval rate", TEAL),
            ("Amount", "Approved exposure   /   NT$", BLUE),
            ("Loss", "Estimated approved ECL   /   NT$", GOLD),
        ]
    ):
        sheet(
            "K",
            t,
            (20 + 444 * i, 300, 432, 114),
            value=k,
            mark="Text",
            big=True,
            color=c,
        )
    field(
        "K",
        "Route",
        f'IF {approve} THEN "Approve" ELSEIF {decline} THEN "Direct decline" ELSE "Review queue" END',
        typ="string",
    )
    sheet(
        "K",
        "Routing before capacity   /   clients",
        (20, 428, 646, 183),
        "Route",
        "applicants",
        "applicants",
        color=TEAL,
    )
    field(
        "L",
        "Selected",
        "ROUND([threshold]*100,0)=[Parameters].[Low]",
        typ="boolean",
        dim=True,
    )
    field(
        "L",
        "ExposureNT",
        "SUM(IF [Selected] THEN [approved] ELSE 0 END)*[Parameters].[EAD]",
        INT,
    )
    sheet(
        "L",
        "Approved exposure per risk band   /   NT$",
        (678, 428, 662, 183),
        "band",
        "ExposureNT",
        "ExposureNT",
        color=BLUE,
    )
    field("L", "Cutoff", 'STR(INT(ROUND(100*[threshold],0)))+"%"', typ="string")
    field(
        "L",
        "ScenarioLoss",
        "SUM([approved_pd_sum])*[Parameters].[EAD]*[Parameters].[LGD]/100",
        "n#,##0.00",
    )

    for i, (k, t, c) in enumerate(
        [
            ("approved", "Approval only   /   clients", TEAL),
            ("review", "All referrals before triage", BLUE),
            ("ScenarioLoss", "Hypothetical ECL   /   NT$", GOLD),
        ]
    ):
        sheet("L", t, (20 + 444 * i, 625, 432, 194), "Cutoff", k, k, color=c)
    label(
        "Bottom row compares independent approval cutoffs.    •    ECL = approved PD sum × assumed EAD × LGD.    •    No loss is assigned to pending reviews.",
        20,
        825,
        1320,
        34,
        10,
        GRAY,
        NAVY,
    )
    finish()


if __name__ == "__main__":
    executive()
    models()
    policy()
