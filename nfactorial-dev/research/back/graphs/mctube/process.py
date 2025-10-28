import asyncio

import magic
import requests
from sqlalchemy import select, and_, text

from models import User, YoutubeVideo
from models.mctube import YouTubeVideoStatus
from models.usage import Usage
from services.email_service import send_report_email
from core.config import config
from graphs.base import Graph, Node
from openai import OpenAI
from core.posthog_log import posthog_log as posthog
from graphs.common.file_processing.parsers import PdfParser, PPTXParser
from models.pitch_file import ReportFile
import re

from .transcriber import TransribeVideoNode
from .nuggets_cooker import CookNuggetsNode
from .nuggets_packer import PackNuggetsNode
from .models import Nugget
from services.email_service import send_nuggets_email
# TODO movde to config??
second = 1000
minute = 60 * second
hour = 60 * minute

slice_size = 20 * minute
slice_offset = 5 * second
from .exceptions import CustomStatusError

class ProcessVideoNode(Node):

    node_name = "Processing Nuggets Order"

    def run(self, youtube_video: YoutubeVideo):
        
        try:
            self.run_node(TransribeVideoNode, youtube_video)

            nuggets: list[Nugget] = self.run_node(CookNuggetsNode, youtube_video)

            self.run_node(PackNuggetsNode, youtube_video, nuggets)

            youtube_video.status = YouTubeVideoStatus.DONE
            self.db.commit()
        except CustomStatusError as e:
            youtube_video.status = YouTubeVideoStatus.ERROR
            youtube_video.status_message = e.get_message()
            result =  self.db.execute(
                select(Usage).where(
                    and_(
                        Usage.user_id == youtube_video.user_id,
                        Usage.is_active == True,
                        text("(details->>'agent_type') = :agent_type")
                    )
                ).params(agent_type='youtube')
            )
            usage = result.scalars().first()

            current_count = usage.details.get("videos_created", 0)
            new_details = dict(usage.details)
            new_details["videos_created"] = max(current_count - 1, 0)  # TODO Check if we need negative numbers

            # Update using SQLAlchemy's update
            from sqlalchemy import update
            stmt = (
                update(Usage)
                .where(Usage.id == usage.id)
                .values(details=new_details)
            )
            self.db.execute(stmt)
            self.db.flush()
            self.db.refresh(usage)
            print(f"Reverted - videos_created: {usage.details.get('videos_created')}")
            print("we have decremented the usage dont worry brother")
            self.db.commit()
            raise e    
        except Exception as e:
            youtube_video.status = YouTubeVideoStatus.ERROR
            youtube_video.status_message = "Something went wrong. Please try again later."
            result = self.db.execute(
                select(Usage).where(
                    and_(
                        Usage.user_id == youtube_video.user_id,
                        Usage.is_active == True,
                        text("(details->>'agent_type') = :agent_type")
                    )
                ).params(agent_type='youtube')
            )
            usage = result.scalars().first()

            current_count = usage.details.get("videos_created", 0)
            new_details = dict(usage.details)
            new_details["videos_created"] = max(current_count - 1, 0)  # TODO Check if we need negative numbers

            # Update using SQLAlchemy's update
            from sqlalchemy import update
            stmt = (
                update(Usage)
                .where(Usage.id == usage.id)
                .values(details=new_details)
            )
            self.db.execute(stmt)
            self.db.flush()
            self.db.refresh(usage)
            print(f"Reverted - videos_created: {usage.details.get('videos_created')}")
            print("we have decremented the usage dont worry brother")
            self.db.commit()
            raise e    


class PutOrderForNuggets(Graph):

    node_name = "Put Order For Nuggets, Fries and Diet Coke"
    graph_version = "youtube"

    def run(self, youtube_video_id: str):
        youtube_video = self.db.query(YoutubeVideo).filter_by(id=youtube_video_id).one()
        self.run_node(ProcessVideoNode, youtube_video=youtube_video)
        
        send_nuggets_email(youtube_video)


class ProcessUrl(Graph):

    node_name = "Youtube url to youtube video model"
    graph_version = "youtube"

 
    def normalize_youtube_url(self, url: str):
        patterns = [
            r"(?:https?://)?(?:www\.)?youtube\.com/watch\?v=([^&]+)",  # Standard YouTube URL
            r"(?:https?://)?(?:www\.)?youtube\.com/v/([^?&]+)",       # /v/ format
            r"(?:https?://)?(?:www\.)?youtube\.com/embed/([^?&]+)",   # Embed format
            r"(?:https?://)?(?:www\.)?youtu\.be/([^?&]+)",            # Shortened URL
            r"(?:https?://)?(?:www\.)?youtube\.com/live/([^?&]+)",    # Live format
        ]

        for pattern in patterns:
            match = re.search(pattern, url)
            if match:
                video_id = match.group(1)
                return f"https://www.youtube.com/watch?v={video_id}"

        raise ValueError("Invalid YouTube URL")


    def run(self, url: str, user_id: str):
        url = self.normalize_youtube_url(url)
        if not user_id:
            user_id = None

        youtube_video = YoutubeVideo(
            url=url,
            status=YouTubeVideoStatus.PENDING,
            user_id=user_id,
            slice_size=slice_size,
            slice_offset=slice_offset,
            transcripts=None,
        )
        self.db.add(youtube_video)
        self.db.commit()

        return youtube_video.id
