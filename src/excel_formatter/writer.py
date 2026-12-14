"""Build spreadsheet tables from the same rows exposed by the Python API."""
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from domain.models import EngineResult, InputPayload
from excel_formatter.workbook import build_workbook_schema


def _table(sheet, rows):
    columns = list(dict.fromkeys(key for row in rows for key in row))
    if not columns:
        return
    for i, label in enumerate(columns, 1):
        cell = sheet.cell(1, i, label)
        cell.data_type = "s"
        cell.font = Font(name="Calibri", color="FFFFFF", bold=True)
        cell.fill = PatternFill("solid", fgColor="125A64")
        cell.alignment = Alignment(wrap_text=True, vertical="center")
        sheet.column_dimensions[get_column_letter(i)].width = min(38, max(15, len(label)+3))
    sheet.row_dimensions[1].height = 35
    for n, row in enumerate(rows, 2):
        for i, key in enumerate(columns, 1):
            value = row.get(key, 0)
            cell = sheet.cell(n, i, value)
            if isinstance(value, str):
                cell.data_type = "s"
            elif key != "Period":
                cell.number_format = '#,##0.00;[Red](#,##0.00);0.00'
            if n % 2 == 0:
                cell.fill = PatternFill("solid", fgColor="EDF6F5")
    sheet.freeze_panes = "B2"
    sheet.auto_filter.ref = sheet.dimensions


def write_excel(result: EngineResult, payload: InputPayload, output_path: str) -> str:
    path = Path(output_path)
    if path.suffix.lower() != ".xlsx":
        raise ValueError("Expected an .xlsx output path")
    path.parent.mkdir(parents=True, exist_ok=True)
    schema = build_workbook_schema(result)
    book = Workbook()
    book.active.title = "Cash Flow"
    _table(book.active, schema.cash_flow_rows)
    _table(book.create_sheet("Stage CF"), schema.stage_rows)
    book.save(path)
    return str(path)
