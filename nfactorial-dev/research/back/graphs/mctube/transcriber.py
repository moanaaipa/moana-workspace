from concurrent.futures import ThreadPoolExecutor
import magic
import requests
from sqlalchemy import select
from pydantic import BaseModel, Field
from pytubefix import YouTube
import os
import pathlib
import difflib
from pydub import AudioSegment
from openai import OpenAI
from core.config import config
from openai.types.audio.transcription_verbose import TranscriptionVerbose
from langchain_openai import AzureChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage, AIMessage
from collections import Counter
import string

from models import User, YoutubeVideo
from models.mctube import YouTubeVideoStatus
from services.email_service import send_report_email
from core.config import config
from graphs.base import Graph, Node
from openai import OpenAI
from core.posthog_log import posthog_log as posthog
from graphs.common.file_processing.parsers import PdfParser, PPTXParser
from models.pitch_file import ReportFile
import re
from langsmith import traceable
import shutil
import random

from .exceptions import VideoTooLongError, InvalidYoutubeUrlError
from .const import MAX_VIDEO_LENGTH

class TransribeVideoNode(Node):

    node_name = "Preparing text from video"

    data_dir = "./youtube_data/"

    @traceable(name="Downloading")
    def download(self, youtube_video: YoutubeVideo):
        youtube_video.status = YouTubeVideoStatus.DOWNLOADING
        self.db.commit()

        proxies = config.PROXIES
        random.shuffle(proxies)

        for proxy in proxies:
            try:
                proxy_settings = {
                    "http": f"http://{proxy}",
                    "https": f"https://{proxy}"
                }

                yt = YouTube(youtube_video.url, client='WEB', proxies=proxy_settings)

                youtube_video.title = yt.title
                youtube_video.thumbnail_url = yt.thumbnail_url
                youtube_video.duration = yt.length
                self.db.commit()

                if yt.length > MAX_VIDEO_LENGTH * 60:
                    raise VideoTooLongError(MAX_VIDEO_LENGTH)

                audio_path = self.data_dir + youtube_video.title + "/"

                os.makedirs(audio_path, exist_ok=True)

                ys = yt.streams.get_audio_only()
                path = ys.download(output_path=audio_path, filename="audio")

                return path
            except VideoTooLongError as e:
                raise e
            except Exception as e:
                self.log(f"Error: {e}")
                pass
        
        raise InvalidYoutubeUrlError(youtube_video.url)

    @traceable(name="Slicing")
    def slice(self, youtube_video: YoutubeVideo, audio_path: str):
        youtube_video.status = YouTubeVideoStatus.SLICING
        self.db.commit()
        audio = AudioSegment.from_file(audio_path)

        path = pathlib.Path(audio_path)
        audio_dir = path.parent

        slice_size = youtube_video.slice_size
        slice_offset = youtube_video.slice_offset

        slices = []
        for i in range(0, len(audio), slice_size):
            left = max(0, i - slice_offset)
            right = min(len(audio), i + slice_size + slice_offset)

            part: AudioSegment = audio[left:right]

            slice_path = audio_dir / f"{path.stem}_{i // slice_size}.mp3"

            if not slice_path.exists():
                part.export(
                    slice_path,
                    format="mp3",
                    bitrate="64k",
                )
            slices.append(slice_path)

        return slices

    @traceable(name="Transcribing")
    def transcribe(self, youtube_video: YoutubeVideo, slice_paths: list[str]):
        youtube_video.status = YouTubeVideoStatus.TRANSCRIBING
        self.db.commit()

        transcripts: list[TranscriptionVerbose] = []

        client = OpenAI()

        def process_slice(slice_path):
            path = pathlib.Path(slice_path)
            with open(path, "rb") as audio_file:
                for _ in range(3):
                    try:
                        # with self.redis.lock(f"whisper_1"):
                        transcript = client.audio.transcriptions.create(
                            file=audio_file,
                            model="whisper-1",
                            response_format="verbose_json",
                            timestamp_granularities=["segment"],
                        )
                        break
                    except Exception as e:
                        self.log(e)
                        import time
                        time.sleep(65)
                else:
                    raise Exception("Failed to transcribe")
            transcript.duration = str(transcript.duration)
            return transcript
        
        # sequential
        transcripts = [process_slice(slice_path) for slice_path in slice_paths]

        # parallel
        # max_workers = 4
        # with ThreadPoolExecutor(max_workers=max_workers) as executor:
        #     transcripts = list(executor.map(process_slice, slice_paths))

        youtube_video.transcripts = list(
            map(lambda x: x.model_dump_json(), transcripts)
        )
        self.db.commit()

    def run(self, youtube_video: YoutubeVideo):

        if youtube_video.transcripts:
            self.log("Transcripts already exist")
            return

        audio_path = self.download(youtube_video)

        # TODO parallelize this
        slice_paths = self.slice(youtube_video, audio_path)

        self.transcribe(youtube_video, slice_paths)
        
        shutil.rmtree(self.data_dir + youtube_video.title)
