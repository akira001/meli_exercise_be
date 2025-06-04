from pydantic import BaseModel
from datetime import datetime
from typing import Optional

class WorkoutBodyPartItem(BaseModel):
    id: Optional[str] = None
    workoutCode: Optional[str] = None
    name: Optional[str] = None
    officialName: Optional[str] = None
    workoutBase: Optional[str] = None
    workoutBaseName: Optional[str] = None
    image: Optional[str] = None
    thumbnail: Optional[str] = None
    difficulty: Optional[str] = None
    speedDifficulty: Optional[str] = None
    countPerSet: Optional[int] = None
    pose: Optional[str] = None
    effect: Optional[str] = None
    posture: Optional[str] = None
    howto: Optional[str] = None
    respiration: Optional[str] = None
    caution: Optional[str] = None
    explain: Optional[str] = None
    status: Optional[str] = None
    statusAt: Optional[datetime] = None
    dementiaWorkout: Optional[str] = None
    insertAt: Optional[datetime] = None
    updateAt: Optional[datetime] = None

class BodyPartItem(BaseModel):
    id: Optional[str] = None
    name: Optional[str] = None
    region: Optional[str] = None
    area: Optional[str] = None
    bodypartType: Optional[str] = None


class BodyPartDetail(BaseModel):
    id: Optional[str] = None
    workoutCode: Optional[str] = None
    name: Optional[str] = None
    officialName: Optional[str] = None
    workoutBase: Optional[str] = None
    workoutBaseName: Optional[str] = None
    image: Optional[str] = None
    thumbnail: Optional[str] = None
    difficulty: Optional[str] = None
    speedDifficulty: Optional[str] = None
    countPerSet: Optional[int] = None
    pose: Optional[str] = None
    effect: Optional[str] = None
    posture: Optional[str] = None
    howto: Optional[str] = None
    respiration: Optional[str] = None
    caution: Optional[str] = None
    explain: Optional[str] = None
    status: Optional[str] = None
    statusAt: Optional[datetime] = None
    dementiaWorkout: Optional[str] = None
    insertAt: Optional[datetime] = None
    updateAt: Optional[datetime] = None