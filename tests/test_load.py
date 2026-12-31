import io

import pandas as pd
import pytest

from datalens.pipeline.load import LoadError, clean_column_names, list_sheets, load_table


def make_excel() -> bytes:
    buffer = io.BytesIO()
    with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
        pd.DataFrame({"A": [1]}).to_excel(writer, sheet_name="First", index=False)
        pd.DataFrame({"B": [2, 3]}).to_excel(writer, sheet_name="Second", index=False)
    return buffer.getvalue()


def test_column_names_are_clean_and_unique():
    names = clean_column_names(["Unit Price", "unit_price", "Sales (INR)", ""])
    assert names == ["unit_price", "unit_price_2", "sales_inr", "column_4"]


def test_excel_sheets_can_be_listed_and_picked():
    data = make_excel()
    assert list_sheets(data, "x.xlsx") == ["First", "Second"]
    assert len(load_table(data, "x.xlsx", "Second")) == 2


@pytest.mark.parametrize("data", [b"a;b\n1;2\n", b"a,b\n1,2\n,\n"])
def test_csv_delimiters_and_blank_rows(data):
    df = load_table(data, "x.csv")
    assert df.shape == (1, 2)


def test_non_utf8_csv():
    df = load_table("city,n\nM\u00fcnchen,1\n".encode("cp1252"), "x.csv")
    assert df["city"][0] == "M\u00fcnchen"


@pytest.mark.parametrize("data,name", [(b"", "x.csv"), (b"a,b\n", "x.csv"), (b"junk", "x.xlsx")])
def test_bad_files_raise_load_error(data, name):
    with pytest.raises(LoadError):
        load_table(data, name)


def test_camel_case_names_are_split():
    names = clean_column_names(["InvoiceNo", "CustomerID", "UnitPrice", "SALES"])
    assert names == ["invoice_no", "customer_id", "unit_price", "sales"]
