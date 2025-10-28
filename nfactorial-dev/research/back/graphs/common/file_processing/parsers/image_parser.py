import base64

import requests
from graphs.base import AgentGraph
from models.file import File
from core.config import config
from .base_parser import BaseParser

class ImageParser(BaseParser):

    @classmethod
    def get_image_type(cls) -> str:
        raise NotImplementedError
        
    @classmethod
    def get_content(cls, file_bytes: bytes) -> str:
        base64_image = base64.b64encode(file_bytes).decode("utf-8")
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {config.OPENAI_API_KEY}"
        }
        image_type = cls.get_image_type()
        payload = {
            "model": "gpt-4o",
            "messages": [
                {
                    "role": "system",
                    "content": (
                        "You are a highly capable document parser specialized in extracting text from images. "
                        "Your task is to extract and summarize all text in the image. Include all relevant information "
                        "you can recognize, such as titles, labels, or captions."
                    )
                },
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:image/{image_type};base64,{base64_image}"
                            }
                        }
                    ]
                }
            ],
            "max_tokens": 1000
        }

        response = requests.post(
            "https://api.openai.com/v1/chat/completions", 
            headers=headers, 
            json=payload
        )
        
        response_data = response.json()
        if "choices" in response_data:
            return response_data["choices"][0]["message"]["content"]
        else:
            raise Exception("Image processing failed or no readable text found")


class ImageJpegParser(ImageParser):
    
    @classmethod
    def get_image_type(cls) -> str:
        return "jpeg"


class ImagePngParser(ImageParser):
    
    @classmethod
    def get_image_type(cls) -> str:
        return "png"
