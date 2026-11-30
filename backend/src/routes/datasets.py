from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query

from src.cache import write_allowed
from src.domain.contract import RESOURCE
from src.enums import Role
from src.errors import Problem
from src.principal import current_user, require
from src.schemas.corrections import CorrectionItem, CorrectionsInput
from src.schemas.datasets import DatasetDetail, DatasetInput, DatasetItem
from src.schemas.press import PressStartInput, PressStartItem
from src.services import corrections, datasets, press


router = APIRouter(prefix=f"/{RESOURCE}", tags=["Observation batches"])


@router.get("", response_model=list[DatasetItem])
def list_batches(
    limit: Annotated[int, Query(ge=1, le=100)] = 30,
    offset: Annotated[int, Query(ge=0)] = 0,
    _user=Depends(current_user),
):
    return datasets.list_batches(limit, offset)


@router.post("", response_model=DatasetItem, status_code=201)
def ingest(data: DatasetInput, user=Depends(require(Role.ANALYST))):
    if not write_allowed(f"ingest:{user['id']}", 12):
        raise Problem(429, "ingest_limited", "Ingestion quota reached.")
    return datasets.ingest(data, user["id"])


@router.get("/{dataset_id}", response_model=DatasetDetail)
def inspect(dataset_id: UUID, _user=Depends(current_user)):
    return datasets.detail(dataset_id)


@router.post("/{dataset_id}/corrections", response_model=list[CorrectionItem], status_code=201)
def register_corrections(dataset_id: UUID, data: CorrectionsInput, user=Depends(require(Role.ANALYST))):
    if not write_allowed(f"correct:{user['id']}", 12):
        raise Problem(429, "correction_limited", "Correction quota reached.")
    return corrections.register(dataset_id, data.corrections, user["id"])


@router.get("/{dataset_id}/corrections", response_model=list[CorrectionItem])
def list_corrections(
    dataset_id: UUID,
    limit: Annotated[int, Query(ge=1, le=100)] = 30,
    offset: Annotated[int, Query(ge=0)] = 0,
    _user=Depends(current_user),
):
    return corrections.list_corrections(dataset_id, limit, offset)


@router.post("/{dataset_id}/press-starts", response_model=PressStartItem, status_code=201)
def start_press(dataset_id: UUID, data: PressStartInput, user=Depends(require(Role.ANALYST))):
    if not write_allowed(f"press:{user['id']}", 12):
        raise Problem(429, "press_limited", "Press start quota reached.")
    return press.start(dataset_id, data.run_id, user["id"])


@router.get("/{dataset_id}/press-starts", response_model=list[PressStartItem])
def press_history(
    dataset_id: UUID,
    limit: Annotated[int, Query(ge=1, le=100)] = 30,
    offset: Annotated[int, Query(ge=0)] = 0,
    _user=Depends(current_user),
):
    return press.history(dataset_id, limit, offset)
