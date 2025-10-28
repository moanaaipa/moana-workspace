from sqlalchemy import func
from sqlalchemy.orm import Session
from models import File, Webfile
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from core.config import config

def calculate_total_data_volume(db):
    file_volume = db.query(func.sum(func.length(File.file_bytes))).scalar() or 0
    webfile_volume = db.query(func.sum(func.length(Webfile.webfile_content))).scalar() or 0
    
    total_volume_bytes = file_volume + webfile_volume

    total_volume_mb = total_volume_bytes / (1024 ** 2)  # Convert to MB
    total_volume_gb = total_volume_bytes / (1024 ** 3)  # Convert to GB

    return {
        "total_volume_bytes": total_volume_bytes,
        "total_volume_mb": total_volume_mb,
        "total_volume_gb": total_volume_gb
    }

engine = create_engine(
    config.DB_URL,
    pool_size=5,
    max_overflow=5,
    pool_pre_ping=True,
    pool_recycle=3600,
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, expire_on_commit=False, bind=engine)

db = SessionLocal()

result = calculate_total_data_volume(db)
print("Total volume in bytes:", result["total_volume_bytes"])
print("Total volume in MB:", result["total_volume_mb"])
print("Total volume in GB:", result["total_volume_gb"])
