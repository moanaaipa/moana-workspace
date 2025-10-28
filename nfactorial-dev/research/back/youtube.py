import re
import requests
import urllib.request


def get_video_id_from_youtube_url(url: str):
    patterns = [
        r"(?:https?://)?(?:www\.)?youtube\.com/watch\?v=([^&]+)",  # Standard YouTube URL
        r"(?:https?://)?(?:www\.)?youtube\.com/v/([^?&]+)",       # /v/ format
        r"(?:https?://)?(?:www\.)?youtube\.com/embed/([^?&]+)",   # Embed format
        r"(?:https?://)?(?:www\.)?youtu\.be/([^?&]+)",            # Shortened URL
    ]

    for pattern in patterns:
        match = re.search(pattern, url)
        if match:
            video_id = match.group(1)
            return video_id

    raise ValueError("Invalid YouTube URL")


video_id = get_video_id_from_youtube_url("https://www.youtube.com/watch?v=tcpe4SZHrPI")


url = "https://youtube-mp3-download1.p.rapidapi.com/dl"
querystring = { "id": video_id }
headers = {
	"x-rapidapi-key": "613db94f45msh7679521dad90c53p1a0cbcjsn45775e63f2ce",
	"x-rapidapi-host": "youtube-mp3-download1.p.rapidapi.com"
}
response = requests.get(url, headers=headers, params=querystring)

print(response.json())

urllib.request.urlretrieve("https://mp3api.ytjar.info/mp3.php?id=NBtPMSLeLmNsiFlfUdAhX8Ph9AuXscMaCttfVmZW3Z0QudJvoOLPECXHFwE1S%2Bt4ImimiQrOb%2FZrikbm91VmIbrFEEYe&return=0", "audio.mp3")