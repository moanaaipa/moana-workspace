from typing import List
import uuid
from fastapi import APIRouter, Depends, Response, UploadFile
from fastapi.exceptions import HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from database.session import get_db
from models import (
    User,
    Budget,
    BankStatement,
)
from api.dependencies import clerk_authentication_with_user, get_usage_service
from dataclasses import dataclass

from services.usage_service import UsageService
from tasks.agent_tasks import process_budget_task
import logging
from fastapi import HTTPException
from dateutil.relativedelta import relativedelta
from graphs.common.file_processing.parsers.bank_statement_parser import BankStatementParser


logger = logging.getLogger(__name__)

router = APIRouter()

@router.post("/api/budget/upload")
async def budget_upload(
    files: List[UploadFile] = [],
    db: AsyncSession = Depends(get_db),
    user: User = Depends(clerk_authentication_with_user),
    usage_service: UsageService = Depends(get_usage_service),
):    
    if not files:
        raise HTTPException(status_code=400, detail="No bank statements uploaded")
    
    await usage_service.usage_validate(user.id, 'budget')
    
    budget_id = str(uuid.uuid4())
    budget = Budget(
        id=budget_id,
        user_id=user.id,
    )
    db.add(budget)
    await db.commit()
    
    file_data_list = []
    for file in files:
        file_data = await file.read()
        file_data_list.append(file_data)
        statement_id = str(uuid.uuid4())
        row = BankStatement(
            id=statement_id,
            budget_id=budget_id,
            file_bytes=file_data,
        )
        db.add(row)
        await db.commit()
    
    process_budget_task.delay(budget_id, user.id)

    total_pages = 0
    for file_data in file_data_list:
        total_pages += BankStatementParser.get_pages_count(file_data)

    eta = max(total_pages * 60, 30)
    intervals = ["days", "hours", "minutes", "seconds"]
    eta_ai = relativedelta(seconds=eta)
    eta_ai_str = " ".join(
        "{} {}".format(getattr(eta_ai, k), k)
        for k in intervals
        if getattr(eta_ai, k)
    )

    return {
        "status": "ok",
        "budget_id": budget_id,
        "eta": eta_ai_str,
    }


@router.get("/api/budget/status/{budget_id}")
async def get_budget_status(
    budget_id: str,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(clerk_authentication_with_user)
):
    result = await db.execute(select(Budget).where(Budget.id == budget_id))
    budget = result.scalar_one_or_none()
    if not budget:
        raise HTTPException(status_code=404, detail="Budget not found")

    if budget.user_id != user.id and user.email != 'support@nfactorial.dev' :
        raise HTTPException(status_code=403, detail="Forbidden")
    return {
        "status": budget.status,
        "insights": budget.insights
    }


@dataclass(frozen=True)
class BudgetDownloadRequest:
    budget_id: str
    type: str


@router.post("/api/budget/download")
async def budget_download(
    request: BudgetDownloadRequest,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(clerk_authentication_with_user)
):
    result = await db.execute(select(Budget).where(Budget.id == request.budget_id))
    budget = result.scalar_one_or_none()
    if not budget:
        raise HTTPException(status_code=404, detail="Budget not found")

    if budget.user_id != user.id and user.email != 'support@nfactorial.dev':
        raise HTTPException(status_code=403, detail="Forbidden")
    
    if request.type == "json":
        return budget.report_json
    
    return Response(content=budget.report_bytes, media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")


@dataclass(frozen=True)
class BudgetDeleteRequest:
    budget_id: str

@router.post("/api/budget/delete")
async def delete_report(
    request: BudgetDeleteRequest,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(clerk_authentication_with_user)
):
    result = await db.execute(select(Budget).options(selectinload(Budget.bank_statements)).where(Budget.id == request.budget_id))
    budget = result.scalar_one_or_none()
    if not budget:
        raise HTTPException(status_code=404, detail="Budget not found")

    if budget.user_id != user.id and user.email != 'support@nfactorial.dev':
        raise HTTPException(status_code=403, detail="Forbidden")
    
    for statement in budget.bank_statements:
        await db.delete(statement)
    await db.delete(budget)
    await db.commit()

    return {
        "status": "ok"
    }