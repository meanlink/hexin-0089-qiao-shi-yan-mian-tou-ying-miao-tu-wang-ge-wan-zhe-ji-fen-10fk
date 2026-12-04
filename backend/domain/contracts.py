from typing import Annotated

from pydantic import BaseModel, Field, model_validator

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
