from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, model_validator

Code=Annotated[str,Field(min_length=3,max_length=30,pattern=r"^[A-Z0-9]+(?:-[A-Z0-9]+)*$")]


class EditionIn(BaseModel):
    source_ref: Code
    reference_ref: Code
    registry_mark: Code


class CellIn(BaseModel):
    cell_no: int=Field(ge=1,le=64)
    angle_deg: float=Field(ge=0,le=60,allow_inf_nan=False)
    gap_mm: float=Field(ge=0,le=20,allow_inf_nan=False)
    edge_offset_mm: float=Field(ge=0,le=24,allow_inf_nan=False)
    continuity: float=Field(ge=0,le=1,allow_inf_nan=False)


class RecheckCellIn(BaseModel):
    """A cell to re-measure. ``version`` is the cell reading version the
    submitter based the edit on (the "原读数版本" from the item query)."""

    model_config = ConfigDict(extra="ignore")

    cell_no: int=Field(ge=1,le=64)
    angle_deg: float=Field(ge=0,le=60,allow_inf_nan=False)
    gap_mm: float=Field(ge=0,le=20,allow_inf_nan=False)
    edge_offset_mm: float=Field(ge=0,le=24,allow_inf_nan=False)
    continuity: float=Field(ge=0,le=1,allow_inf_nan=False)
    version: int | None=Field(default=None,ge=1,le=1_000_000)


class RecheckIn(BaseModel):
    """Supplementary test for only the named cells of one field copy."""

    model_config = ConfigDict(extra="ignore")

    cells: list[RecheckCellIn]=Field(min_length=1,max_length=64)
    idempotency_key: str | None=Field(default=None,min_length=1,max_length=200)
    note: str | None=Field(default=None,max_length=500)

    @model_validator(mode="before")
    @classmethod
    def normalize(cls, data):
        if isinstance(data, list):
            data = {"cells": data}
        if not isinstance(data, dict):
            return data
        out = dict(data)
        if not out.get("cells"):
            for key in ("items", "readings", "cell_readings", "recheck_cells",
                        "supplement_cells", "rows", "grid_cells"):
                if out.get(key):
                    out["cells"] = out[key]
                    break
        for key in ("idempotencyKey", "Idempotency-Key", "IdempotencyKey",
                    "client_token", "client_request_id", "request_id",
                    "dedup_key", "idempotency", "token", "key"):
            if not out.get("idempotency_key") and out.get(key) is not None:
                out["idempotency_key"] = str(out[key])
                break
        cells = out.get("cells")
        if isinstance(cells, list):
            normalized = []
            for cell in cells:
                if isinstance(cell, dict):
                    item = dict(cell)
                    if item.get("cell_no") is None:
                        for no_key in ("cell", "no", "grid_cell", "cellNumber", "cell_number"):
                            if item.get(no_key) is not None:
                                item["cell_no"] = item[no_key]
                                break
                    if item.get("version") is None:
                        for version_key in ("base_version", "reading_version",
                                            "cell_version", "expected_version",
                                            "revision", "baseRevision", "versioned_reading"):
                            if item.get(version_key) is not None:
                                item["version"] = item[version_key]
                                break
                    normalized.append(item)
                else:
                    normalized.append(cell)
            out["cells"] = normalized
        return out

    @model_validator(mode="after")
    def unique_cells(self):
        if len({cell.cell_no for cell in self.cells}) != len(self.cells):
            raise ValueError("Grid cell numbers must be unique in one supplementary test")
        return self


class CopyIn(BaseModel):
    code: Code
    board_code: Code
    source_ref: Code
    reference_ref: Code
    cells: list[CellIn]=Field(min_length=3,max_length=64)

    @model_validator(mode="after")
    def unique_cells(self):
        if len({cell.cell_no for cell in self.cells})!=len(self.cells):
            raise ValueError("Grid cell numbers must be unique in the observation")
        return self


class WitnessIn(BaseModel):
    sheet_code: Code
    checked_mark: Code


class ReturnIn(BaseModel):
    return_code: Code
