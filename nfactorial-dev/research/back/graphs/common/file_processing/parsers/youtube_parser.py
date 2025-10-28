import http
import json
import time
from graphs.base import AgentGraph
from models.file import File
from .base_parser import BaseParser
import re
from urllib.parse import quote
from core.config import config
from youtube_transcript_api import YouTubeTranscriptApi



class YoutubeParser(BaseParser):

    @classmethod
    def check(cls, file: File) -> bool:
        regex = r'^https?://((([a-z]{2,3}\.)?youtube\.com)|youtu\.be)/'
        url = file.webfile_url
        return re.match(regex, url) is not None

    @staticmethod
    def extract_video_id(url: str) -> str:
        # Match YouTube video ID patterns
        video_id_regex = r"(?:https?://)?(?:www\.)?(?:youtube\.com/watch\?v=|youtu\.be/|youtube\.com/embed/)([a-zA-Z0-9_-]{11})"
        match = re.search(video_id_regex, url)
        if match:
            return match.group(1)
        else:
            raise ValueError("Invalid YouTube URL or video ID not found")



    def run(self, file: File):
        url = file.webfile_url

        class StatusException(Exception):
            pass

        # Extract video ID
        try:
            video_id = self.extract_video_id(url)
            self.log(video_id)
        except ValueError as e:
            self.log(f"Failed to extract video ID: {e}")
            file.content = ""
            self.db.commit()
            return


        #Try to parse twice
        for iteration in range(2):
            try:
                # Fetch the transcript
                dict_of_transcript = YouTubeTranscriptApi.get_transcript(video_id)
                final_transcript = " ".join(item['text'] for item in dict_of_transcript)
                self.log(final_transcript)
                file.content = final_transcript
                break
            except Exception as e:
                print(f"Error occurred while fetching Youtube Video: {e}")
                file.content = ""
                continue
        self.db.commit()

