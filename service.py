from sqlalchemy.orm import Session, aliased
from database import SessionLocal
from sqlalchemy import and_, or_
from typing import *
from loguru import logger
from fastapi import Request, UploadFile, HTTPException, status
from fastapi.responses import RedirectResponse, StreamingResponse
import models, schemas
import boto3
import jwt
from datetime import datetime, timezone, date, time
import requests
import math
import os
import json
import random
import asyncio
from pathlib import Path
from dotenv import load_dotenv
from agents import (
    Agent,
    Runner,
    RunConfig,
    ModelSettings,
    InputGuardrail,
    OutputGuardrail,
)
import agent_session_store as store


load_dotenv()


def convert_to_datetime(date_string):
    if date_string is None:
        return datetime.now()
    if not date_string.strip():
        return datetime.now()
    if "T" in date_string:
        try:
            return datetime.fromisoformat(date_string.replace("Z", "+00:00"))
        except ValueError:
            date_part = date_string.split("T")[0]
            try:
                return datetime.strptime(date_part, "%Y-%m-%d")
            except ValueError:
                return datetime.now()
    else:
        # Try to determine format based on first segment
        parts = date_string.split("-")
        if len(parts[0]) == 4:
            # Likely YYYY-MM-DD format
            try:
                return datetime.strptime(date_string, "%Y-%m-%d")
            except ValueError:
                return datetime.now()

        # Try DD-MM-YYYY format
        try:
            return datetime.strptime(date_string, "%d-%m-%Y")
        except ValueError:
            return datetime.now()

        # Fallback: try YYYY-MM-DD if not already tried
        if len(parts[0]) != 4:
            try:
                return datetime.strptime(date_string, "%Y-%m-%d")
            except ValueError:
                return datetime.now()

        return datetime.now()


class SessionStoreAdapter:

    def load_session(self, session_id: str) -> dict:
        return store.load_session_memory(session_id)

    def save_session(self, session_id: str, data: dict) -> None:
        store.save_session_memory(session_id, data)


_memory_adapter = SessionStoreAdapter()


async def agent_create_session(body: str):
    """Start a new chat session."""
    meta = store.create_session(title=body, session_id=body)
    return meta


async def agent_get_history(session_id: str):
    """Return the human-readable message history for a session."""
    if not store.get_session(session_id):
        raise HTTPException(404, "Session not found")
    messages = store.get_chat_history(session_id)
    return {"session_id": session_id, "messages": messages}


async def _agent_generate_title(
    first_message: str, run_config: RunConfig, agent: Agent
) -> str:
    """Ask the LLM for a short 4-word session title from the first user message."""
    try:
        result = await asyncio.wait_for(
            Runner.run(
                agent,
                f"Give a 4-word title (no quotes, no punctuation) that summarises this message: {first_message[:300]}",
                run_config=run_config,
            ),
            timeout=15,
        )
        title = str(result.final_output).strip()[:60]
        return title if title else first_message[:40]
    except Exception:
        return first_message[:40]


async def get_share_cards(
    request: Request,
    db: Session,
):

    query = db.query(models.ShareCards)

    share_cards_all = query.all()
    share_cards_all = (
        [new_data.to_dict() for new_data in share_cards_all]
        if share_cards_all
        else share_cards_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"share_cards_all": share_cards_all},
    }
    return res


async def post_platform_auth_package_mayson_auth_user_login(
    request: Request,
    db: Session,
    raw_data: schemas.PostPlatformAuthPackageMaysonAuthUserLogin,
):
    email: str = raw_data.email
    password: str = raw_data.password

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == email))

    oneRecord = query.first()

    oneRecord = (
        (oneRecord.to_dict() if hasattr(oneRecord, "to_dict") else vars(oneRecord))
        if oneRecord
        else oneRecord
    )

    if oneRecord:
        from passlib.hash import md5_crypt

        password_hash_mayson = oneRecord["password"]
        password_valid = md5_crypt.verify(password, password_hash_mayson)
        if password_valid:
            validated_password = True
        else:
            validated_password = False
    else:
        validated_password = False

    login_status: str = "Login initiated"

    if validated_password:

        login_status = "Login success"

    else:

        raise HTTPException(status_code=401, detail="Bad credentials.")

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == email))

    user_record = query.first()

    user_record = (
        (
            user_record.to_dict()
            if hasattr(user_record, "to_dict")
            else vars(user_record)
        )
        if user_record
        else user_record
    )

    import jwt
    from datetime import timezone

    secret_key = """Vjx2GVCurhs4k-Tg1uJf6m1zI9mF7nxKTjfVikE9IHk="""
    bs_jwt_payload = {
        "exp": int(datetime.now(timezone.utc).timestamp() + 86400),
        "data": user_record,
    }

    generated_jwt = jwt.encode(bs_jwt_payload, secret_key, algorithm="HS256")

    login_status = "Login successful"

    res = {
        "status": 200,
        "message": "Login successful",
        "data": {"jwt": generated_jwt, "login_status": login_status},
    }
    return res


async def get_platform_auth_package_mayson_sso_auth_callback(
    request: Request,
    db: Session,
):

    user_identity: str = "i"

    user_password: str = "top_secret_area_51"

    from passlib.hash import md5_crypt

    encrypt_pass = md5_crypt.hash(user_password)

    # get user email from request

    try:
        param_obj = dict(request.query_params)

        not_found_page = "https://mayson.dev/not-found"
        user_identity = param_obj.get(
            "user_email", "no-user-identity-received-from-backend"
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == user_identity))
    has_a_record = query.count() > 0

    if has_a_record:
        pass

    else:

        record_to_be_added = {"email": user_identity, "password": encrypt_pass}
        new_users = models.Users(**record_to_be_added)
        db.add(new_users)
        db.commit()
        db.refresh(new_users)
        post_user_record = new_users.to_dict()

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == user_identity))

    user_record = query.first()

    user_record = (
        (
            user_record.to_dict()
            if hasattr(user_record, "to_dict")
            else vars(user_record)
        )
        if user_record
        else user_record
    )

    import jwt
    from datetime import timezone

    secret_key = """Vjx2GVCurhs4k-Tg1uJf6m1zI9mF7nxKTjfVikE9IHk="""
    bs_jwt_payload = {
        "exp": int(datetime.now(timezone.utc).timestamp() + 86400),
        "data": user_record,
    }

    generated_jwt = jwt.encode(bs_jwt_payload, secret_key, algorithm="HS256")

    # define client

    try:
        request_token = generated_jwt or "no-generated-jwt"
        request_provider = param_obj.get("provider", "no-provider-from-backend")
        final_url = f'{param_obj.get("frontend-redirect", not_found_page)}?token={request_token}&provider={request_provider}'

        return RedirectResponse(url=final_url)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    res = {
        "status": 200,
        "message": "The request has been successfully processed",
        "data": {"message": "success_response"},
    }
    return res


async def post_platform_auth_package_mayson_auth_user_register(
    request: Request,
    db: Session,
    raw_data: schemas.PostPlatformAuthPackageMaysonAuthUserRegister,
):
    email: str = raw_data.email
    password: str = raw_data.password

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == email))

    existing_record = query.first()

    existing_record = (
        (
            existing_record.to_dict()
            if hasattr(existing_record, "to_dict")
            else vars(existing_record)
        )
        if existing_record
        else existing_record
    )

    if existing_record:

        raise HTTPException(status_code=400, detail="User already exists.")
    else:
        pass

    from passlib.hash import md5_crypt

    encrypt_pass = md5_crypt.hash(password)

    record_to_be_added = {"email": email, "password": encrypt_pass}
    new_users = models.Users(**record_to_be_added)
    db.add(new_users)
    db.commit()
    db.refresh(new_users)
    post_user_record = new_users.to_dict()

    res = {"status": 200, "message": "User registered successfully", "data": {}}
    return res


async def get_users(
    request: Request,
    db: Session,
):

    query = db.query(models.Users)

    users_all = query.all()
    users_all = (
        [new_data.to_dict() for new_data in users_all] if users_all else users_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_all": users_all},
    }
    return res


async def get_users_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.id == id))

    users_one = query.first()

    users_one = (
        (users_one.to_dict() if hasattr(users_one, "to_dict") else vars(users_one))
        if users_one
        else users_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_one": users_one},
    }
    return res


async def get_levels(
    request: Request,
    db: Session,
):

    query = db.query(models.Levels)

    levels_all = query.all()
    levels_all = (
        [new_data.to_dict() for new_data in levels_all] if levels_all else levels_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"levels_all": levels_all},
    }
    return res


async def get_levels_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Levels)
    query = query.filter(and_(models.Levels.id == id))

    levels_one = query.first()

    levels_one = (
        (levels_one.to_dict() if hasattr(levels_one, "to_dict") else vars(levels_one))
        if levels_one
        else levels_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"levels_one": levels_one},
    }
    return res


async def post_levels(
    request: Request,
    db: Session,
    raw_data: schemas.PostLevels,
):
    name: str = raw_data.name
    description: str = raw_data.description
    shape_type: str = raw_data.shape_type
    path_definition: str = raw_data.path_definition
    unlock_threshold: Union[int, float] = raw_data.unlock_threshold
    sort_order: Union[int, float] = raw_data.sort_order

    record_to_be_added = {
        "name": name,
        "shape_type": shape_type,
        "sort_order": sort_order,
        "description": description,
        "path_definition": path_definition,
        "unlock_threshold": unlock_threshold,
    }
    new_levels = models.Levels(**record_to_be_added)
    db.add(new_levels)
    db.commit()
    db.refresh(new_levels)
    levels_inserted_record = new_levels.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"levels_inserted_record": levels_inserted_record},
    }
    return res


async def get_leaderboard_entries(
    request: Request,
    db: Session,
):

    query = db.query(models.LeaderboardEntries)

    leaderboard_entries_all = query.all()
    leaderboard_entries_all = (
        [new_data.to_dict() for new_data in leaderboard_entries_all]
        if leaderboard_entries_all
        else leaderboard_entries_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"leaderboard_entries_all": leaderboard_entries_all},
    }
    return res


async def get_leaderboard_entries_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.LeaderboardEntries)
    query = query.filter(and_(models.LeaderboardEntries.id == id))

    leaderboard_entries_one = query.first()

    leaderboard_entries_one = (
        (
            leaderboard_entries_one.to_dict()
            if hasattr(leaderboard_entries_one, "to_dict")
            else vars(leaderboard_entries_one)
        )
        if leaderboard_entries_one
        else leaderboard_entries_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"leaderboard_entries_one": leaderboard_entries_one},
    }
    return res


async def post_leaderboard_entries(
    request: Request,
    db: Session,
    raw_data: schemas.PostLeaderboardEntries,
):
    user_id: Union[int, float] = raw_data.user_id
    level_id: Union[int, float] = raw_data.level_id
    best_score: float = raw_data.best_score
    tier_label: str = raw_data.tier_label
    attempt_id: Union[int, float] = raw_data.attempt_id
    submitted_at_dt: str = convert_to_datetime(raw_data.submitted_at_dt)
    updated_at_dt: str = convert_to_datetime(raw_data.updated_at_dt)

    record_to_be_added = {
        "user_id": user_id,
        "level_id": level_id,
        "attempt_id": attempt_id,
        "best_score": best_score,
        "tier_label": tier_label,
        "updated_at_dt": updated_at_dt,
        "submitted_at_dt": submitted_at_dt,
    }
    new_leaderboard_entries = models.LeaderboardEntries(**record_to_be_added)
    db.add(new_leaderboard_entries)
    db.commit()
    db.refresh(new_leaderboard_entries)
    leaderboard_entries_inserted_record = new_leaderboard_entries.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {
            "leaderboard_entries_inserted_record": leaderboard_entries_inserted_record
        },
    }
    return res


async def put_leaderboard_entries_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutLeaderboardEntriesId,
):
    id: str = raw_data.id
    user_id: Union[int, float] = raw_data.user_id
    level_id: Union[int, float] = raw_data.level_id
    best_score: float = raw_data.best_score
    tier_label: str = raw_data.tier_label
    attempt_id: Union[int, float] = raw_data.attempt_id
    submitted_at_dt: str = convert_to_datetime(raw_data.submitted_at_dt)
    updated_at_dt: str = convert_to_datetime(raw_data.updated_at_dt)

    query = db.query(models.LeaderboardEntries)
    query = query.filter(and_(models.LeaderboardEntries.id == id))
    leaderboard_entries_edited_record = query.first()

    if leaderboard_entries_edited_record:
        for key, value in {
            "id": id,
            "user_id": user_id,
            "level_id": level_id,
            "attempt_id": attempt_id,
            "best_score": best_score,
            "tier_label": tier_label,
            "updated_at_dt": updated_at_dt,
            "submitted_at_dt": submitted_at_dt,
        }.items():
            setattr(leaderboard_entries_edited_record, key, value)

        db.commit()

        db.refresh(leaderboard_entries_edited_record)

        leaderboard_entries_edited_record = (
            leaderboard_entries_edited_record.to_dict()
            if hasattr(leaderboard_entries_edited_record, "to_dict")
            else vars(leaderboard_entries_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {
            "leaderboard_entries_edited_record": leaderboard_entries_edited_record
        },
    }
    return res


async def delete_leaderboard_entries_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.LeaderboardEntries)
    query = query.filter(and_(models.LeaderboardEntries.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        leaderboard_entries_deleted = record_to_delete.to_dict()
    else:
        leaderboard_entries_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"leaderboard_entries_deleted": leaderboard_entries_deleted},
    }
    return res


async def get_profiles(
    request: Request,
    db: Session,
):

    query = db.query(models.Profiles)

    profiles_all = query.all()
    profiles_all = (
        [new_data.to_dict() for new_data in profiles_all]
        if profiles_all
        else profiles_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"profiles_all": profiles_all},
    }
    return res


async def get_profiles_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Profiles)
    query = query.filter(and_(models.Profiles.id == id))

    profiles_one = query.first()

    profiles_one = (
        (
            profiles_one.to_dict()
            if hasattr(profiles_one, "to_dict")
            else vars(profiles_one)
        )
        if profiles_one
        else profiles_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"profiles_one": profiles_one},
    }
    return res


async def post_profiles(
    request: Request,
    db: Session,
    raw_data: schemas.PostProfiles,
):
    user_id: Union[int, float] = raw_data.user_id
    username: str = raw_data.username
    unlocked_levels: Union[int, float] = raw_data.unlocked_levels
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "user_id": user_id,
        "username": username,
        "created_at_dt": created_at_dt,
        "unlocked_levels": unlocked_levels,
    }
    new_profiles = models.Profiles(**record_to_be_added)
    db.add(new_profiles)
    db.commit()
    db.refresh(new_profiles)
    profiles_inserted_record = new_profiles.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"profiles_inserted_record": profiles_inserted_record},
    }
    return res


async def post_users(
    request: Request,
    db: Session,
    raw_data: schemas.PostUsers,
):
    email: str = raw_data.email
    password: str = raw_data.password
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "email": email,
        "password": password,
        "created_at_dt": created_at_dt,
    }
    new_users = models.Users(**record_to_be_added)
    db.add(new_users)
    db.commit()
    db.refresh(new_users)
    users_inserted_record = new_users.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_inserted_record": users_inserted_record},
    }
    return res


async def put_users_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutUsersId,
):
    id: str = raw_data.id
    email: str = raw_data.email
    password: str = raw_data.password
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.id == id))
    users_edited_record = query.first()

    if users_edited_record:
        for key, value in {
            "id": id,
            "email": email,
            "password": password,
            "created_at_dt": created_at_dt,
        }.items():
            setattr(users_edited_record, key, value)

        db.commit()

        db.refresh(users_edited_record)

        users_edited_record = (
            users_edited_record.to_dict()
            if hasattr(users_edited_record, "to_dict")
            else vars(users_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_edited_record": users_edited_record},
    }
    return res


async def delete_users_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        users_deleted = record_to_delete.to_dict()
    else:
        users_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_deleted": users_deleted},
    }
    return res


async def put_profiles_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutProfilesId,
):
    id: str = raw_data.id
    user_id: Union[int, float] = raw_data.user_id
    username: str = raw_data.username
    unlocked_levels: Union[int, float] = raw_data.unlocked_levels
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.Profiles)
    query = query.filter(and_(models.Profiles.id == id))
    profiles_edited_record = query.first()

    if profiles_edited_record:
        for key, value in {
            "id": id,
            "user_id": user_id,
            "username": username,
            "created_at_dt": created_at_dt,
            "unlocked_levels": unlocked_levels,
        }.items():
            setattr(profiles_edited_record, key, value)

        db.commit()

        db.refresh(profiles_edited_record)

        profiles_edited_record = (
            profiles_edited_record.to_dict()
            if hasattr(profiles_edited_record, "to_dict")
            else vars(profiles_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"profiles_edited_record": profiles_edited_record},
    }
    return res


async def delete_profiles_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Profiles)
    query = query.filter(and_(models.Profiles.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        profiles_deleted = record_to_delete.to_dict()
    else:
        profiles_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"profiles_deleted": profiles_deleted},
    }
    return res


async def put_levels_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutLevelsId,
):
    id: str = raw_data.id
    name: str = raw_data.name
    description: str = raw_data.description
    shape_type: str = raw_data.shape_type
    path_definition: str = raw_data.path_definition
    unlock_threshold: Union[int, float] = raw_data.unlock_threshold
    sort_order: Union[int, float] = raw_data.sort_order

    query = db.query(models.Levels)
    query = query.filter(and_(models.Levels.id == id))
    levels_edited_record = query.first()

    if levels_edited_record:
        for key, value in {
            "id": id,
            "name": name,
            "shape_type": shape_type,
            "sort_order": sort_order,
            "description": description,
            "path_definition": path_definition,
            "unlock_threshold": unlock_threshold,
        }.items():
            setattr(levels_edited_record, key, value)

        db.commit()

        db.refresh(levels_edited_record)

        levels_edited_record = (
            levels_edited_record.to_dict()
            if hasattr(levels_edited_record, "to_dict")
            else vars(levels_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"levels_edited_record": levels_edited_record},
    }
    return res


async def delete_levels_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Levels)
    query = query.filter(and_(models.Levels.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        levels_deleted = record_to_delete.to_dict()
    else:
        levels_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"levels_deleted": levels_deleted},
    }
    return res


async def get_attempts(
    request: Request,
    db: Session,
):

    query = db.query(models.Attempts)

    attempts_all = query.all()
    attempts_all = (
        [new_data.to_dict() for new_data in attempts_all]
        if attempts_all
        else attempts_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"attempts_all": attempts_all},
    }
    return res


async def get_attempts_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Attempts)
    query = query.filter(and_(models.Attempts.id == id))

    attempts_one = query.first()

    attempts_one = (
        (
            attempts_one.to_dict()
            if hasattr(attempts_one, "to_dict")
            else vars(attempts_one)
        )
        if attempts_one
        else attempts_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"attempts_one": attempts_one},
    }
    return res


async def post_attempts(
    request: Request,
    db: Session,
    raw_data: schemas.PostAttempts,
):
    user_id: Union[int, float] = raw_data.user_id
    level_id: Union[int, float] = raw_data.level_id
    score_percentage: float = raw_data.score_percentage
    tier_label: str = raw_data.tier_label
    drawn_path_data: str = raw_data.drawn_path_data
    is_best_score: Union[int, float] = raw_data.is_best_score
    attempted_at_dt: str = convert_to_datetime(raw_data.attempted_at_dt)
    expires_at_dt: str = convert_to_datetime(raw_data.expires_at_dt)

    record_to_be_added = {
        "user_id": user_id,
        "level_id": level_id,
        "tier_label": tier_label,
        "expires_at_dt": expires_at_dt,
        "is_best_score": is_best_score,
        "attempted_at_dt": attempted_at_dt,
        "drawn_path_data": drawn_path_data,
        "score_percentage": score_percentage,
    }
    new_attempts = models.Attempts(**record_to_be_added)
    db.add(new_attempts)
    db.commit()
    db.refresh(new_attempts)
    attempts_inserted_record = new_attempts.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"attempts_inserted_record": attempts_inserted_record},
    }
    return res


async def put_attempts_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutAttemptsId,
):
    id: str = raw_data.id
    user_id: Union[int, float] = raw_data.user_id
    level_id: Union[int, float] = raw_data.level_id
    score_percentage: float = raw_data.score_percentage
    tier_label: str = raw_data.tier_label
    drawn_path_data: str = raw_data.drawn_path_data
    is_best_score: Union[int, float] = raw_data.is_best_score
    attempted_at_dt: str = convert_to_datetime(raw_data.attempted_at_dt)
    expires_at_dt: str = convert_to_datetime(raw_data.expires_at_dt)

    query = db.query(models.Attempts)
    query = query.filter(and_(models.Attempts.id == id))
    attempts_edited_record = query.first()

    if attempts_edited_record:
        for key, value in {
            "id": id,
            "user_id": user_id,
            "level_id": level_id,
            "tier_label": tier_label,
            "expires_at_dt": expires_at_dt,
            "is_best_score": is_best_score,
            "attempted_at_dt": attempted_at_dt,
            "drawn_path_data": drawn_path_data,
            "score_percentage": score_percentage,
        }.items():
            setattr(attempts_edited_record, key, value)

        db.commit()

        db.refresh(attempts_edited_record)

        attempts_edited_record = (
            attempts_edited_record.to_dict()
            if hasattr(attempts_edited_record, "to_dict")
            else vars(attempts_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"attempts_edited_record": attempts_edited_record},
    }
    return res


async def delete_attempts_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Attempts)
    query = query.filter(and_(models.Attempts.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        attempts_deleted = record_to_delete.to_dict()
    else:
        attempts_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"attempts_deleted": attempts_deleted},
    }
    return res


async def get_share_cards_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.ShareCards)
    query = query.filter(and_(models.ShareCards.id == id))

    share_cards_one = query.first()

    share_cards_one = (
        (
            share_cards_one.to_dict()
            if hasattr(share_cards_one, "to_dict")
            else vars(share_cards_one)
        )
        if share_cards_one
        else share_cards_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"share_cards_one": share_cards_one},
    }
    return res


async def post_share_cards(
    request: Request,
    db: Session,
    raw_data: schemas.PostShareCards,
):
    attempt_id: Union[int, float] = raw_data.attempt_id
    user_id: Union[int, float] = raw_data.user_id
    level_id: Union[int, float] = raw_data.level_id
    score_percentage: float = raw_data.score_percentage
    tier_label: str = raw_data.tier_label
    card_token: str = raw_data.card_token
    image_url: str = raw_data.image_url
    generated_at_dt: str = convert_to_datetime(raw_data.generated_at_dt)

    record_to_be_added = {
        "user_id": user_id,
        "level_id": level_id,
        "image_url": image_url,
        "attempt_id": attempt_id,
        "card_token": card_token,
        "tier_label": tier_label,
        "generated_at_dt": generated_at_dt,
        "score_percentage": score_percentage,
    }
    new_share_cards = models.ShareCards(**record_to_be_added)
    db.add(new_share_cards)
    db.commit()
    db.refresh(new_share_cards)
    share_cards_inserted_record = new_share_cards.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"share_cards_inserted_record": share_cards_inserted_record},
    }
    return res


async def put_share_cards_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutShareCardsId,
):
    id: str = raw_data.id
    attempt_id: Union[int, float] = raw_data.attempt_id
    user_id: Union[int, float] = raw_data.user_id
    level_id: Union[int, float] = raw_data.level_id
    score_percentage: float = raw_data.score_percentage
    tier_label: str = raw_data.tier_label
    card_token: str = raw_data.card_token
    image_url: str = raw_data.image_url
    generated_at_dt: str = convert_to_datetime(raw_data.generated_at_dt)

    query = db.query(models.ShareCards)
    query = query.filter(and_(models.ShareCards.id == id))
    share_cards_edited_record = query.first()

    if share_cards_edited_record:
        for key, value in {
            "id": id,
            "user_id": user_id,
            "level_id": level_id,
            "image_url": image_url,
            "attempt_id": attempt_id,
            "card_token": card_token,
            "tier_label": tier_label,
            "generated_at_dt": generated_at_dt,
            "score_percentage": score_percentage,
        }.items():
            setattr(share_cards_edited_record, key, value)

        db.commit()

        db.refresh(share_cards_edited_record)

        share_cards_edited_record = (
            share_cards_edited_record.to_dict()
            if hasattr(share_cards_edited_record, "to_dict")
            else vars(share_cards_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"share_cards_edited_record": share_cards_edited_record},
    }
    return res


async def delete_share_cards_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.ShareCards)
    query = query.filter(and_(models.ShareCards.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        share_cards_deleted = record_to_delete.to_dict()
    else:
        share_cards_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"share_cards_deleted": share_cards_deleted},
    }
    return res


async def get_platform_auth_package_mayson_sso_auth_login_google(
    request: Request,
    db: Session,
):

    # define client

    try:
        import httpx

        async def google_login():
            async with httpx.AsyncClient() as client:
                headers = {
                    "Authorization": "Bearer v4.public.eyJlbWFpbF9pZCI6ICJwYXZpdGFyLnJhbmFAbWF5c29uLmRldiIsICJ1c2VyX2lkIjogIjg2NDZmOTlkYmM5ZTRhYzk5NmY2NmJiZjkwODk5ZTFiIiwgIm9yZ19pZCI6ICJOQSIsICJzdGF0ZSI6ICJzaWdudXAiLCAicm9sZV9uYW1lIjogIk5BIiwgInJvbGVfaWQiOiAiTkEiLCAicGxhbl9pZCI6ICIxMDEiLCAiYWNjb3VudF92ZXJpZmllZCI6ICIxIiwgImFjY291bnRfc3RhdHVzIjogIjAiLCAidXNlcl9uYW1lIjogIlBhdml0YXJSYW5hIiwgInNpZ251cF9xdWVzdGlvbiI6IDMsICJ0b2tlbl9saW1pdCI6IG51bGwsICJ0b2tlbl90eXBlIjogImFjY2VzcyIsICJleHAiOiAxNzc5NjkzNjE3LCAiZXhwaXJ5X3RpbWUiOiAxNzc5NjkzNjE3fUxG5XWEDNt5IFz1yjkA8_xF0-G7aQcrWoIQi7BbJqtXiJlTeNGLo67PNvzWwsEDfRr2bGntXDpeUTbKOsbGTwE",
                    "Content-Type": "application/json",
                }

                res = await client.get(
                    "https://cc1fbde45ead-in-south-01.mayson.dev/sigma/api/v1/sso/auth/google/login?collection_id=coll_a63b5166669f4361a2799f280211649f",
                    headers=headers,
                )

            res.raise_for_status()

            try:
                response_obj = dict(res.json())
                final_url = response_obj.get("value")
                return final_url
            except Exception as e:
                return f"https://mayson.dev/not-found?reason={str(e)}"

        return RedirectResponse(url=await google_login())
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    res = {
        "status": 200,
        "message": "The request has been successfully processed",
        "data": {"message": "success_response"},
    }
    return res


async def get_platform_auth_package_mayson_sso_auth_me(
    request: Request,
    db: Session,
):

    # get auth header

    try:
        auth_header = request.headers.get("authorization")
        auth_header = (
            auth_header[7:]
            if auth_header and auth_header.lower().startswith("bearer ")
            else auth_header
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    import jwt

    try:
        user_profile = jwt.decode(
            auth_header,
            """Vjx2GVCurhs4k-Tg1uJf6m1zI9mF7nxKTjfVikE9IHk=""",
            algorithms=["HS256"],
        )
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token has expired.")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token.")

    # profile_data = user_profile["data"]

    try:
        profile_data = user_profile["data"]
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    res = {
        "status": 200,
        "message": "The request has been successfully processed",
        "data": {"user_profile": profile_data},
    }
    return res
