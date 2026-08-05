from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.pet import Pet
from app.models.user import User
from app.schemas.pet import PetCreate, PetRead

router = APIRouter()


@router.post("", response_model=PetRead, status_code=201)
def create_pet(payload: PetCreate, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> Pet:
    pet = Pet(owner_id=current_user.id, **payload.model_dump(mode="json"))
    db.add(pet)
    db.commit()
    db.refresh(pet)
    return pet


@router.get("", response_model=list[PetRead])
def list_pets(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> list[Pet]:
    return list(db.scalars(select(Pet).where(Pet.owner_id == current_user.id)))


@router.get("/{pet_id}", response_model=PetRead)
def get_pet(pet_id: UUID, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> Pet:
    pet = db.get(Pet, pet_id)
    if pet is None or pet.owner_id != current_user.id:
        raise HTTPException(status_code=404, detail="Pet not found")
    return pet
