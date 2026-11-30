"""Streaming O(1)-memory Python stdlib XLSX reader preserving original UCI sheets and timestamps."""

from __future__ import annotations

import datetime as dt
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path
from typing import Dict, Iterator, List, Tuple


def _col_letters(cell_ref: str) -> str:
    return "".join(ch for ch in cell_ref if ch.isalpha())


def excel_serial_to_datetime(serial_str: str, date1904: bool = False) -> dt.datetime:
    val = float(serial_str)
    epoch = dt.datetime(1904, 1, 1) if date1904 else dt.datetime(1899, 12, 30)
    # Round to nearest second to avoid float-microsecond representation noise from IEEE-754 serial dates
    delta = dt.timedelta(days=val)
    raw_dt = epoch + delta
    if raw_dt.microsecond >= 500_000:
        raw_dt = raw_dt.replace(microsecond=0) + dt.timedelta(seconds=1)
    else:
        raw_dt = raw_dt.replace(microsecond=0)
    return raw_dt


def inspect_workbook_sheets(xlsx_path: Path) -> Dict[str, object]:
    with zipfile.ZipFile(xlsx_path, "r") as zf:
        wb_root = ET.fromstring(zf.read("xl/workbook.xml"))
        rels_root = ET.fromstring(zf.read("xl/_rels/workbook.xml.rels"))
        rel_map = {
            el.attrib["Id"]: el.attrib["Target"].lstrip("/")
            for el in rels_root
            if el.attrib.get("Id") and el.attrib.get("Target")
        }
        date1904 = any(
            el.tag.endswith("workbookPr") and el.attrib.get("date1904") in ("1", "true")
            for el in wb_root.iter()
        )
        sheets: List[Tuple[str, str]] = []
        for el in wb_root.iter():
            if el.tag.endswith("}sheet") or el.tag == "sheet":
                name = el.attrib.get("name", "")
                rid = next((v for k, v in el.attrib.items() if k.endswith("id")), "")
                target = rel_map.get(rid, "")
                if target and not target.startswith("xl/"):
                    target = f"xl/{target}"
                sheets.append((name, target))
        return {"date1904": date1904, "sheets": sheets}


def iter_xlsx_rows(xlsx_path: Path) -> Iterator[Tuple[str, int, Dict[str, str | None]]]:
    """Stream all sheets in order as (sheet_name, row_number, row_dict) keyed by header strings."""
    meta = inspect_workbook_sheets(xlsx_path)
    date1904 = bool(meta["date1904"])
    sheets: List[Tuple[str, str]] = meta["sheets"]  # type: ignore[assignment]

    with zipfile.ZipFile(xlsx_path, "r") as zf:
        shared_strings: List[str] = []
        if "xl/sharedStrings.xml" in zf.namelist():
            with zf.open("xl/sharedStrings.xml") as ss_fp:
                root = None
                for event, elem in ET.iterparse(ss_fp, events=("start", "end")):
                    if event == "start" and root is None:
                        root = elem
                    elif event == "end" and elem.tag.endswith("}si"):
                        shared_strings.append(
                            "".join(t.text or "" for t in elem.iter() if t.tag.endswith("}t"))
                        )
                        if root is not None:
                            root.clear()

        for sheet_name, xml_member in sheets:
            headers: Dict[str, str] = {}
            row_idx = 0
            with zf.open(xml_member) as s_fp:
                root = None
                for event, elem in ET.iterparse(s_fp, events=("start", "end")):
                    if event == "start" and root is None:
                        root = elem
                    elif event == "end" and elem.tag.endswith("}row"):
                        row_idx += 1
                        cells: Dict[str, str | None] = {}
                        for cell in elem:
                            col = _col_letters(cell.attrib.get("r", ""))
                            ctype = cell.attrib.get("t")
                            if ctype == "inlineStr":
                                val = "".join(t.text or "" for t in cell.iter() if t.tag.endswith("}t"))
                            else:
                                v_el = next((x for x in cell if x.tag.endswith("}v")), None)
                                val = v_el.text if v_el is not None else None
                                if ctype == "s" and val is not None:
                                    val = shared_strings[int(val)]
                            if col:
                                cells[col] = val

                        if row_idx == 1:
                            headers = {col: str(val).strip() for col, val in cells.items() if val is not None}
                        else:
                            record = {h_name: cells.get(col) for col, h_name in headers.items()}
                            record["_date1904"] = "1" if date1904 else "0"  # type: ignore[assignment]
                            yield sheet_name, row_idx, record

                        if root is not None:
                            root.clear()
