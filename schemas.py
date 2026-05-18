from pydantic import BaseModel,Field,field_validator

import datetime

import uuid

from typing import Any, Dict, List,Optional,Tuple,Union

import re

class Attempts(BaseModel):
    user_id: int
    level_id: int
    score_percentage: float
    tier_label: str
    drawn_path_data: Optional[str]=None
    is_best_score: int
    attempted_at_dt: Any
    expires_at_dt: Optional[Any]=None


class ReadAttempts(BaseModel):
    user_id: int
    level_id: int
    score_percentage: float
    tier_label: str
    drawn_path_data: Optional[str]=None
    is_best_score: int
    attempted_at_dt: Any
    expires_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class LeaderboardEntries(BaseModel):
    user_id: int
    level_id: int
    best_score: float
    tier_label: str
    attempt_id: Optional[Union[int, float]]=None
    submitted_at_dt: Any
    updated_at_dt: Any


class ReadLeaderboardEntries(BaseModel):
    user_id: int
    level_id: int
    best_score: float
    tier_label: str
    attempt_id: Optional[Union[int, float]]=None
    submitted_at_dt: Any
    updated_at_dt: Any
    class Config:
        from_attributes = True


class Levels(BaseModel):
    name: str
    description: Optional[str]=None
    shape_type: str
    path_definition: str
    unlock_threshold: int
    sort_order: int


class ReadLevels(BaseModel):
    name: str
    description: Optional[str]=None
    shape_type: str
    path_definition: str
    unlock_threshold: int
    sort_order: int
    class Config:
        from_attributes = True


class Profiles(BaseModel):
    user_id: int
    username: str
    unlocked_levels: int
    created_at_dt: Optional[Any]=None


class ReadProfiles(BaseModel):
    user_id: int
    username: str
    unlocked_levels: int
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class ShareCards(BaseModel):
    attempt_id: int
    user_id: int
    level_id: int
    score_percentage: float
    tier_label: str
    card_token: str
    image_url: Optional[str]=None
    generated_at_dt: Optional[Any]=None


class ReadShareCards(BaseModel):
    attempt_id: int
    user_id: int
    level_id: int
    score_percentage: float
    tier_label: str
    card_token: str
    image_url: Optional[str]=None
    generated_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class Users(BaseModel):
    email: str
    password: str
    created_at_dt: Optional[Any]=None


class ReadUsers(BaseModel):
    email: str
    password: str
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True




class PostPlatformAuthPackageMaysonAuthUserLogin(BaseModel):
    email: str = Field(..., max_length=100)
    password: str = Field(..., max_length=100)

    class Config:
        from_attributes = True



class PostPlatformAuthPackageMaysonAuthUserRegister(BaseModel):
    email: str = Field(..., max_length=100)
    password: str = Field(..., max_length=100)

    class Config:
        from_attributes = True



class PostLevels(BaseModel):
    name: str = Field(..., max_length=50)
    description: Optional[str]=None
    shape_type: str = Field(..., max_length=20)
    path_definition: str = Field(..., max_length=100)
    unlock_threshold: int = Field(...)
    sort_order: int = Field(...)

    class Config:
        from_attributes = True



class PostLeaderboardEntries(BaseModel):
    user_id: int = Field(...)
    level_id: int = Field(...)
    best_score: Any = Field(...)
    tier_label: str = Field(..., max_length=20)
    attempt_id: Optional[int]=None
    submitted_at_dt: str = Field(..., max_length=100)
    updated_at_dt: str = Field(..., max_length=100)

    class Config:
        from_attributes = True



class PutLeaderboardEntriesId(BaseModel):
    id: str = Field(..., max_length=100)
    user_id: int = Field(...)
    level_id: int = Field(...)
    best_score: Any = Field(...)
    tier_label: str = Field(..., max_length=20)
    attempt_id: Optional[int]=None
    submitted_at_dt: str = Field(..., max_length=100)
    updated_at_dt: str = Field(..., max_length=100)

    class Config:
        from_attributes = True



class PostProfiles(BaseModel):
    user_id: int = Field(...)
    username: str = Field(..., max_length=20)
    unlocked_levels: int = Field(...)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostUsers(BaseModel):
    email: str = Field(..., max_length=255)
    password: str = Field(..., max_length=255)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutUsersId(BaseModel):
    id: str = Field(..., max_length=100)
    email: str = Field(..., max_length=255)
    password: str = Field(..., max_length=255)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutProfilesId(BaseModel):
    id: str = Field(..., max_length=100)
    user_id: Union[int, float] = Field(...)
    username: str = Field(..., max_length=20)
    unlocked_levels: Union[int, float] = Field(...)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutLevelsId(BaseModel):
    id: str = Field(..., max_length=100)
    name: str = Field(..., max_length=50)
    description: Optional[str]=None
    shape_type: str = Field(..., max_length=20)
    path_definition: str = Field(..., max_length=100)
    unlock_threshold: Union[int, float] = Field(...)
    sort_order: Union[int, float] = Field(...)

    class Config:
        from_attributes = True



class PostAttempts(BaseModel):
    user_id: Union[int, float] = Field(...)
    level_id: Union[int, float] = Field(...)
    score_percentage: Any = Field(...)
    tier_label: str = Field(..., max_length=20)
    drawn_path_data: Optional[str]=None
    is_best_score: Union[int, float] = Field(...)
    attempted_at_dt: str = Field(..., max_length=100)
    expires_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutAttemptsId(BaseModel):
    id: str = Field(..., max_length=100)
    user_id: Union[int, float] = Field(...)
    level_id: Union[int, float] = Field(...)
    score_percentage: Any = Field(...)
    tier_label: str = Field(..., max_length=20)
    drawn_path_data: Optional[str]=None
    is_best_score: Union[int, float] = Field(...)
    attempted_at_dt: str = Field(..., max_length=100)
    expires_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostShareCards(BaseModel):
    attempt_id: Union[int, float] = Field(...)
    user_id: Union[int, float] = Field(...)
    level_id: Union[int, float] = Field(...)
    score_percentage: Any = Field(...)
    tier_label: str = Field(..., max_length=20)
    card_token: str = Field(..., max_length=64)
    image_url: Optional[str]=None
    generated_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutShareCardsId(BaseModel):
    id: str = Field(..., max_length=100)
    attempt_id: Union[int, float] = Field(...)
    user_id: Union[int, float] = Field(...)
    level_id: Union[int, float] = Field(...)
    score_percentage: Any = Field(...)
    tier_label: str = Field(..., max_length=20)
    card_token: str = Field(..., max_length=64)
    image_url: Optional[str]=None
    generated_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



# Query Parameter Validation Schemas

class GetUsersIdQueryParams(BaseModel):
    """Query parameter validation for get_users_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetLevelsIdQueryParams(BaseModel):
    """Query parameter validation for get_levels_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetLeaderboardEntriesIdQueryParams(BaseModel):
    """Query parameter validation for get_leaderboard_entries_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteLeaderboardEntriesIdQueryParams(BaseModel):
    """Query parameter validation for delete_leaderboard_entries_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetProfilesIdQueryParams(BaseModel):
    """Query parameter validation for get_profiles_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteUsersIdQueryParams(BaseModel):
    """Query parameter validation for delete_users_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteProfilesIdQueryParams(BaseModel):
    """Query parameter validation for delete_profiles_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteLevelsIdQueryParams(BaseModel):
    """Query parameter validation for delete_levels_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetAttemptsIdQueryParams(BaseModel):
    """Query parameter validation for get_attempts_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteAttemptsIdQueryParams(BaseModel):
    """Query parameter validation for delete_attempts_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetShareCardsIdQueryParams(BaseModel):
    """Query parameter validation for get_share_cards_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteShareCardsIdQueryParams(BaseModel):
    """Query parameter validation for delete_share_cards_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True
