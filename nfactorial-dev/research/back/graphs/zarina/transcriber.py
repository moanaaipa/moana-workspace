from urllib.parse import unquote, urlparse
from pydantic import BaseModel, Field
from pytubefix import YouTube
import os
import pathlib

from pydub import AudioSegment
from openai import OpenAI
import requests
from core.config import config
from openai.types.audio.transcription_verbose import TranscriptionVerbose

from models import ZarinaVideo, ZarinaVideoFrame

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
from langchain_openai import AzureChatOpenAI, ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage, AIMessage
import cv2
import base64
from io import BytesIO
from PIL import Image
import os

class TransribeVideoNode(Node):

    node_name = "Preparing text from video"

    data_dir = "./zarina_data/"

    @traceable(name="Downloading")
    def download(self, zarina_video: ZarinaVideo):

        if not zarina_video.title:
            head_resp = requests.head(zarina_video.url, allow_redirects=True)
            if head_resp.status_code != 200:
                raise Exception(f"Failed to retrieve HEAD info. Status code: {head_resp.status_code}")

            content_disposition = head_resp.headers.get('Content-Disposition')
            if content_disposition and 'filename=' in content_disposition:
                filename_part = content_disposition.split('filename=')[-1].strip('";\' ')
                filename = unquote(filename_part)
            else:
                parsed_url = urlparse(zarina_video.url)
                filename = unquote(os.path.basename(parsed_url.path))

            if not filename:
                filename = "downloaded_video.mp4"

            zarina_video.title = filename
            
            self.db.commit()

        destination = os.path.join(self.data_dir, zarina_video.id)
        
        os.makedirs(destination, exist_ok=True)
        
        file_path = os.path.join(destination, zarina_video.title)
                
        with requests.get(zarina_video.url, stream=True) as response:
            response.raise_for_status()
            with open(file_path, 'wb') as file_out:
                for chunk in response.iter_content(chunk_size=8192):
                    if chunk:
                        file_out.write(chunk)
        
        return file_path

    @traceable(name="Slicing")
    def slice(self, zarina_video: ZarinaVideo, video_path: str):

        audio = AudioSegment.from_file(video_path)

        path = pathlib.Path(video_path)
        audio_dir = path.parent

        slice_size = zarina_video.slice_size
        slice_offset = zarina_video.slice_offset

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
    def transcribe(self, zarina_video: ZarinaVideo, slice_paths: list[str]):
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
        
        transcripts = [process_slice(slice_path) for slice_path in slice_paths]

        zarina_video.transcripts = list(
            map(lambda x: x.model_dump_json(), transcripts)
        )
        self.db.commit()

    
    @traceable(name="Choosing Frames")
    def get_frames_time(self, zarina_video: ZarinaVideo):

        transcripts = [TranscriptionVerbose.model_validate_json(transcript) for transcript in zarina_video.transcripts]

        transcripts = [[ {"start": segment.start, "end": segment.end, "text": segment.text} for segment in transcript.segments] for transcript in transcripts]

            
        prompt = """

    You are an intelligent assistant tasked with analyzing a structured video transcript to identify moments where visual context is essential for understanding. Your goal is to process the transcript and:

    1. Pinpoint specific moments (timestamps) in the video where visuals are referenced or implied.
    2. Provide a clear explanation ("Why") for why each visual is needed.
    3. Output the results in a structured format:
    - **Why**: Explain the reasoning behind needing visuals for specific moments.
    - **For Visual**: Provide the exact timestamps for the visuals, formatted as a list.

    ### Input Format:
    The transcript is provided in the following structured format:
    ```python
    [
        {'start': <start_time>, 'end': <end_time>, 'text': <text_segment>},
        ...
    ]
    ```

    ### Output Format:
    - **Why and timestamp**: A explanations describing why visuals are necessary for specific timestamps and the exact timestamps for the visuals.

    ---

    ### Example Input:
    [
        {'start': 1053.0, 'end': 1058.0, 'text': ' данные все еще там, и просто визуально кажется, как будто их нет.'},
        {'start': 1099.0, 'end': 1107.0, 'text': ' Дать ему название, допустим, кофе Лас-Вегасе.'},
        {'start': 1128.0, 'end': 1140.0, 'text': ' Так, теперь я выключил фильтр, у нас ничего не сделано, данные как были, так и остались.'},
        {'start': 1150.0, 'end': 1155.0, 'text': ' И тут у нас есть уже готовые фильтры, кофе Лас-Вегасе,'},
        {'start': 1162.0, 'end': 1168.0, 'text': ' То есть это фильтр, который смотрит на данные, которые супы,'}
    ]

    ---

    ### Example Output:
    **Why:**
    1. The naming of the filter "кофе Лас-Вегасе" may involve an on-screen input or UI element. 1102 second
    2. Turning off the filter and its visual effect on data display needs to be seen to understand the explanation. 1134 second
    3. Demonstration of saved filters in a UI is essential for understanding how to access them. 1153 second
    4. Visualization of the filter showing "супы" data in Los Angeles can help comprehend its effect. 1165 second
    ---

    ### Instructions for the Agent:
    1. Parse the transcript to identify key moments where visuals are referenced or implied.
    2. Provide a clear "Why" explanation for each identified moment and exact timestamps for the visuals.

    This format ensures clarity and actionable results for frame selection.

    Note this visual analysis will be done by another agent who will use the timestamps to extract the relevant frames.
    So the timestamps should be only where visuals are referenced or implied. 
    DO NOT include timestamps for general conversation or non-visual references.

    """

        llm = AzureChatOpenAI(
            azure_deployment="gpt-4o",
            api_version="2023-08-01-preview",
            temperature=0.2,
        )
        llm_backup = ChatOpenAI(
            model="gpt-4o",
            temperature=0.2,
        )
        
        class Frame(BaseModel):
            reason: str = Field(..., title="Why")
            timestamp: float = Field(..., title="Timestamp")
            
        class Response(BaseModel):
            frames : list[Frame] = Field(..., title="Frames")

        frames = []

        for transcript in transcripts:
            text = "\n".join([f"{segment['start']} - {segment['end']}: {segment['text']}" for segment in transcript])
            try: 
                response = llm.with_structured_output(Response).invoke(
                    [
                        SystemMessage(prompt),
                        HumanMessage(text),
                    ]
                )
            except Exception as e:
                llm_backup = llm.with_structured_output(Response).invoke(
                    [
                        SystemMessage(prompt),
                        HumanMessage(text),
                    ]
                )
                
            frames.append([{"timestamp": frame.timestamp, "reason": frame.reason} for frame in response.frames])

        return frames

    @traceable(name="Describing Frames")
    def extract_frames(self, zarina_video: ZarinaVideo, video_path:str, frames: list[str]) -> list[str]:
        # Open the video file
        video = cv2.VideoCapture(video_path)

        # Get the frame rate of the video
        fps = video.get(cv2.CAP_PROP_FPS)
        if not fps or fps <= 0:
            raise ValueError("Failed to retrieve FPS from video file.")

        second = 1000
        
        for idx in range(len(frames)):
            slice_frames = frames[idx]

            for frame in slice_frames:
                print(frame)
                video_second = int(frame["timestamp"] + (zarina_video.slice_size * idx - (0 if idx == 0 else zarina_video.slice_offset)) // second)
                frame_number = int(fps * video_second)

                print(video_second)
                
                # Set the video to the specific frame
                video.set(cv2.CAP_PROP_POS_FRAMES, frame_number)

                # Read the frame
                success, video_frame = video.read()
                if not success:
                    raise ValueError(f"Failed to extract frame at {video_second} seconds.")

                # Convert the frame (BGR to RGB)
                video_frame = cv2.cvtColor(video_frame, cv2.COLOR_BGR2RGB)

                # Use PIL to encode the image as a Base64 string
                pil_image = Image.fromarray(video_frame)
                buffered = BytesIO()
                pil_image.save(buffered, format="JPEG")
                base64_image = base64.b64encode(buffered.getvalue()).decode("utf-8")
                
                prompt = f"""
                You are an intelligent agent tasked with analyzing a video frame to identify key elements that are essential for understanding the visual context. 

                This frame choosen from the video at {frame['timestamp']} seconds.
                Because {frame['reason']}

                Your goal is to process the frame and:
                1. General description of the visual context.
                2. Identify the key elements that are essential for understanding the visual context.
                """


                llm = ChatOpenAI(
                    model="gpt-4o",
                    temperature=0.2,
                    # azure_deployment="gpt-4o",
                    # api_version="2023-08-01-preview",
                    # temperature=0.2,
                )

                msg = llm.invoke(
                            [HumanMessage(
                            content=[
                            {"type": "text", "text": prompt},
                            {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{base64_image}"}},
                            ])]
                            )

                frame["base64"] = base64_image
                frame["description"] = msg.content
                frame["timestamp"] = video_second
        

        video.release()
        
        for slice_frames in frames:            
            for frame in slice_frames:
                zarina_frame = ZarinaVideoFrame(
                    video_id = zarina_video.id,
                    frame_time = frame["timestamp"],
                    reason = frame["reason"],
                    description = frame["description"],
                    b64_img = frame["base64"]
                )
                self.db.add(zarina_frame)
            
        self.db.commit()


    def run(self, zarina_video: ZarinaVideo):

        if zarina_video.transcripts:
            self.log("Transcripts already exist")
            return

        video_path = self.download(zarina_video)

        slice_paths = self.slice(zarina_video, video_path)

        self.transcribe(zarina_video, slice_paths)
        
        frames = self.get_frames_time(zarina_video)
        
        self.extract_frames(zarina_video, video_path, frames)
        
        shutil.rmtree(os.path.join(self.data_dir, zarina_video.id))
