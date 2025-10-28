from datetime import datetime
import io
import re
from fastapi import APIRouter, Depends, Response
from fastapi.exceptions import HTTPException
import pdfplumber
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
import xlsxwriter

from database.session import get_db
from models.usage import Usage
from api.dependencies import clerk_authentication_with_user, get_usage_service
from models.candidate import Candidate
from graphs.common.file_processing.parsers.image_parser import ImageJpegParser
from services.usage_service import UsageService 
from dataclasses import dataclass

from models.agent import Agent
import logging
from fastapi import HTTPException

from models.user import User

from fastapi import UploadFile, File
from io import BytesIO
import pandas as pd
from typing import Dict, List, Union

logger = logging.getLogger(__name__)

router = APIRouter()

@router.post("/api/recruiter/upload-excel")
async def upload_excel(
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
):
    """
    Endpoint to upload and process an Excel file.
    Returns extracted data from all sheets as JSON.
    """
    try:
        # Read file contents
        contents = await file.read()
        
        # Validate file type
        if not file.filename.endswith(('.xlsx', '.xls')):
            raise HTTPException(
                status_code=400,
                detail="Invalid file format. Please upload an Excel file (.xlsx or .xls)"
            )

        # Process the Excel file
        excel_data = process_excel_file(contents)
        
        return {
            "status": "success",
            "message": "Excel file processed successfully",
            "data": excel_data
        }

    except Exception as e:
        logger.error(f"Error processing Excel file: {e}")
        await db.rollback()
        raise HTTPException(status_code=500, detail=f"Error processing Excel file: {str(e)}")

def process_excel_file(file_bytes: bytes) -> Dict[str, dict]:
    try:
        excel_io = BytesIO(file_bytes)
        xls = pd.ExcelFile(excel_io)
        all_tables: Dict[str, dict] = {}

        for sheet_name in xls.sheet_names:
            try:
                df = pd.read_excel(xls, sheet_name=sheet_name)
                
                # Store original column names before cleaning
                original_columns = df.columns.tolist()
                
                # Calculate optimal column widths based on content
                max_lengths = {}
                for column in original_columns:
                    column_length = len(str(column))
                    content_length = df[column].astype(str).str.len().max()
                    max_lengths[column] = max(column_length, content_length or 0)

                # Normalize widths
                total_width = sum(max_lengths.values())
                normalized_widths = {
                    col: max(100, min(300, (length / total_width) * 1200))
                    for col, length in max_lengths.items()
                }

                # Create safe column names for accessing data
                safe_columns = [
                    f"column_{i}" for i in range(len(df.columns))
                ]
                column_mapping = dict(zip(original_columns, safe_columns))
                df.columns = safe_columns

                # Process data
                processed_data = []
                for row in df.to_dict(orient='records'):
                    processed_row = {}
                    for key, value in row.items():
                        if pd.isna(value):
                            processed_row[key] = None
                        elif isinstance(value, pd.Timestamp):
                            processed_row[key] = value.isoformat()
                        else:
                            processed_row[key] = value
                    processed_data.append(processed_row)

                # Store data and metadata
                all_tables[sheet_name] = {
                    "data": processed_data,
                    "columns": {
                        safe_col: {
                            "width": normalized_widths[orig_col],
                            "original_name": str(orig_col)
                        }
                        for orig_col, safe_col in column_mapping.items()
                    }
                }

            except Exception as e:
                logger.error(f"Error processing sheet {sheet_name}: {e}")
                all_tables[sheet_name] = {"error": f"Error reading sheet: {str(e)}"}

        return all_tables

    except Exception as e:
        logger.error(f"Error in process_excel_file: {e}")
        raise Exception(f"Failed to process Excel file: {str(e)}")

@dataclass(frozen=True)
class UploadRequest:
    agent_id: str
    job_description: str
    ideal_candidate_description: str


@router.post("/api/recruiter")
async def upload_job_details(
    request: UploadRequest,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(clerk_authentication_with_user),
):
    try:
        
        agent = (
            (await db.execute(select(Agent).filter_by(id=request.agent_id))).scalars().first()
        )
        if not agent:
            raise HTTPException(status_code=404, detail="Agent not found")
        
        if user.id != agent.user_id and user.email != 'support@nfactorial.dev':
            raise HTTPException(status_code=403, detail="Forbidden")
        
        agent.ideal_candidate_description = request.ideal_candidate_description
        agent.job_description = request.job_description
        await db.commit()
        return {
            "status": "ok",
            "agent_id": agent.id,
        }
    except Exception as e:
        logger.error(f"Error uploading job details: {e}")
        await db.rollback()
        raise HTTPException(status_code=500, detail="Error uploading video")

def create_excel_report(candidates_data):
    output = io.BytesIO()
    workbook = xlsxwriter.Workbook(output)
    
    # Define formats
    header_format = workbook.add_format({
        'bold': True,
        'bg_color': '#4B0082',
        'font_color': 'white',
        'border': 1,
        'align': 'center',
        'valign': 'vcenter'
    })
    
    cell_format = workbook.add_format({
        'border': 1,
        'align': 'left',
        'valign': 'vcenter',
        'text_wrap': True
    })
    
    percentage_format = workbook.add_format({
        'border': 1,
        'num_format': '0%',
        'align': 'center'
    })
    
    decision_format_yes = workbook.add_format({
        'border': 1,
        'bg_color': '#90EE90',
        'align': 'center'
    })
    
    decision_format_hell_yes = workbook.add_format({
        'border': 1,
        'bg_color': '#32CD32',
        'align': 'center',
        'bold': True
    })
    
    # Create Summary worksheet
    summary_sheet = workbook.add_worksheet('Summary')
    summary_headers = ['Всего кандидатов', 'Однозначно да', 'Да', 'Средний процент соответствия']
    
    # Write summary headers
    for col, header in enumerate(summary_headers):
        summary_sheet.write(0, col, header, header_format)
        summary_sheet.set_column(col, col, 15)
    
    # Calculate summary statistics
    total_candidates = len(candidates_data)
    hell_yes_count = sum(1 for c in candidates_data if c['evaluation']['decision'] == 'hell yes')
    yes_count = sum(1 for c in candidates_data if c['evaluation']['decision'] == 'yes')
    avg_fit = sum(c['evaluation']['fit_percentage'] for c in candidates_data) / total_candidates if total_candidates > 0 else 0
    
    # Write summary data
    summary_sheet.write(1, 0, total_candidates, cell_format)
    summary_sheet.write(1, 1, hell_yes_count, cell_format)
    summary_sheet.write(1, 2, yes_count, cell_format)
    summary_sheet.write(1, 3, avg_fit / 100, percentage_format)
    
    # Create Candidates worksheet
    candidates_sheet = workbook.add_worksheet('Candidates')
    
    # Define headers
    headers = [
        'ФИО', 'Текущая должность', 'Местоположение', 'Опыт работы (лет)',
        'Образование', 'Навыки', 'Решение', 'Соответствие %', 'Основное преимущество',
        'Карьерный рост'
    ]
    
    # Set column widths
    column_widths = {
        0: 25,  # Full Name
        1: 30,  # Current Position
        2: 20,  # Location
        3: 15,  # Experience
        4: 35,  # Education
        5: 40,  # Skills
        6: 15,  # Decision
        7: 10,  # Fit %
        8: 40,  # Primary Strength
        9: 35,  # Career Progression
        10: 30,  # Tech Stack
    }
    
    for col, width in column_widths.items():
        candidates_sheet.set_column(col, col, width)
    
    # Write headers
    for col, header in enumerate(headers):
        candidates_sheet.write(0, col, header, header_format)
    
    # Write candidate data
    for row, candidate in enumerate(candidates_data, start=1):
        data = candidate['candidate_data']
        eval_data = candidate['evaluation']
        
        # Determine decision format
        decision_format = (
            decision_format_hell_yes if eval_data['decision'] == 'hell yes'
            else decision_format_yes
        )
        
        # Write candidate information
        candidates_sheet.write(row, 0, data['full_name'], cell_format)
        candidates_sheet.write(row, 1, data['current_position'], cell_format)
        candidates_sheet.write(row, 2, data['location'], cell_format)
        candidates_sheet.write(row, 3, data['experience_years'], cell_format)
        candidates_sheet.write(row, 4, data['education'], cell_format)
        candidates_sheet.write(row, 5, ', '.join(data['skills']), cell_format)
        candidates_sheet.write(row, 6, eval_data['decision'].upper(), decision_format)
        candidates_sheet.write(row, 7, eval_data['fit_percentage'] / 100, percentage_format)
        candidates_sheet.write(row, 8, eval_data['primary_strength']['evidence'], cell_format)
        candidates_sheet.write(row, 9, eval_data['career_progression']['progression_pattern'], cell_format)
    
    workbook.close()
    output.seek(0)
    return output.getvalue()


@router.get("/api/recruiter/exception")
async def test():
    raise HTTPException(status_code=500, detail="Another exception test")


@router.get("/api/recruiter/{agent_id}/export")
async def export_candidates(
    agent_id: str,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(clerk_authentication_with_user),
):
    try:
        # Verify agent exists
        agent = (await db.execute(select(Agent).filter_by(id=agent_id))).scalars().first()
        if not agent:
            raise HTTPException(status_code=404, detail="Agent not found")
        
        if user.id != agent.user_id and user.email != 'support@nfactorial.dev':
            raise HTTPException(status_code=403, detail="Forbidden")
        
        # Get all candidates for the agent
        candidates = (
            await db.execute(select(Candidate).filter_by(agent_id=agent_id))
        ).scalars().all()
        
        if not candidates:
            raise HTTPException(status_code=404, detail="No candidates found for this agent")
        
        # Convert candidates to list of dicts
        candidates_data = [candidate.as_dict() for candidate in candidates]
        
        # Generate Excel file
        excel_data = create_excel_report(candidates_data)
        
        # Generate filename with timestamp
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"candidates_report_{timestamp}.xlsx"
        
        # Return Excel file
        return Response(
            content=excel_data,
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={
                "Content-Disposition": f"attachment; filename={filename}"
            }
        )
        
    except Exception as e:
        logger.error(f"Error exporting candidates: {e}")
        raise HTTPException(status_code=500, detail="Error exporting candidates")