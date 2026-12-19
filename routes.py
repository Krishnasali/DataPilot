from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from engine import infer
from registry import activate, load, versions

router=APIRouter(prefix='/api/models')


class Batch(BaseModel):
    records: list[dict[str,float]] = Field(min_length=1,max_length=5000)
    version: str | None = None


@router.get('')
def list_models():
    return versions()


@router.post('/{version}/activate')
def promote(version: str):
    try:
        return {'active':activate(version)}
    except KeyError as exc:
        raise HTTPException(404,'Unknown model.') from exc


@router.post('/predict')
def predict(batch: Batch):
    try:
        key,spec=load(batch.version)
        return {'version':key,**infer(spec,batch.records)}
    except KeyError as exc:
        raise HTTPException(404,'Register and activate a model or supply a version.') from exc
    except ValueError as exc:
        raise HTTPException(422,str(exc)) from exc
