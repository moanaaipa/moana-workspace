from collections import Counter
import difflib
from models import User, YoutubeVideo, YoutubeNugget
from models.mctube import YouTubeVideoStatus
from core.config import config
from graphs.base import Graph, Node
import re

from openai.types.audio.transcription_verbose import TranscriptionVerbose

from .models import Nugget
from langchain_openai import AzureChatOpenAI, ChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage, AIMessage
from pydantic import BaseModel, Field


def find_most_similar_substring(target, search_string, char_diff_threshold=2):
    target_len = len(target)

    target_count = Counter()
    for ch in target:
        ch = ch.lower()
        if ch.isalpha():
            target_count[ch] += 1

    current_count = Counter()
    for ch in search_string[:target_len]:
        ch = ch.lower()
        if ch.isalpha():
            current_count[ch] += 1

    max_ratio = 0
    most_similar = None

    # Helper function to decide if we should attempt a ratio check
    def passes_filter():
        # Quickly check if character frequencies are "close enough"
        # If difference is too large, no need to do expensive ratio calc.
        diff = 0
        for ch in target_count.keys() | current_count.keys():
            diff += abs(target_count[ch] - current_count[ch])
            if diff > char_diff_threshold:
                return False
        return True

    # Check the first window
    if passes_filter():
        ratio = difflib.SequenceMatcher(
            None, target, search_string[:target_len]
        ).ratio()
        if ratio > max_ratio:
            max_ratio = ratio
            most_similar = search_string[:target_len]

    # Slide over the rest of the string using a rolling window
    for i in range(target_len, len(search_string)):
        # Remove the char going out of the window and add the new char
        outgoing_char = search_string[i - target_len].lower()
        incoming_char = search_string[i].lower()

        # check if letter and not punctuation, can be cyrillic
        if outgoing_char.isalpha():
            current_count[outgoing_char] -= 1
            if current_count[outgoing_char] == 0:
                del current_count[outgoing_char]

        if incoming_char.isalpha():
            current_count[incoming_char] += 1

        # Apply the quick pre-filter
        if passes_filter():
            substring = search_string[i - target_len + 1 : i + 1]
            ratio = difflib.SequenceMatcher(None, target, substring).ratio()
            if ratio > max_ratio:
                max_ratio = ratio
                most_similar = substring

    return most_similar, max_ratio


def subsequence_ratio(target_text, search_text):
    # Remove all whitespace
    target_text_clean = ""
    for ch in target_text:
        if ch.isalpha():
            target_text_clean += ch.lower()
    search_text_clean = ""
    for ch in search_text:
        if ch.isalpha():
            search_text_clean += ch.lower()

    if not target_text_clean:
        # If your_text is empty (after whitespace removal), it's trivially a subsequence
        # and similarity is 1.0
        return True, 1.0

    # Check subsequence and also compute LCS for similarity
    # 1. Check subsequence
    i, j = 0, 0
    while i < len(target_text_clean) and j < len(search_text_clean):
        if target_text_clean[i] == search_text_clean[j]:
            i += 1
        j += 1
    is_subseq = i == len(target_text_clean)

    # 2. Compute LCS for similarity
    dp = [[0] * (len(search_text_clean) + 1) for _ in range(len(target_text_clean) + 1)]
    for x in range(1, len(target_text_clean) + 1):
        for y in range(1, len(search_text_clean) + 1):
            if target_text_clean[x - 1] == search_text_clean[y - 1]:
                dp[x][y] = dp[x - 1][y - 1] + 1
            else:
                dp[x][y] = max(dp[x - 1][y], dp[x][y - 1])
    lcs_len = dp[-1][-1]

    similarity_ratio = lcs_len / len(target_text_clean)
    return similarity_ratio


def find_nuggets_with_llm(nugget: Nugget, transcript: TranscriptionVerbose, llm):
    prompt = """
You are an assistant that has access to the original transcript. You are given one approximate nugget that attempts to summarize or paraphrase a part of the transcript.

Your job:
1. Identify the exact part of the transcript that best corresponds to the meaning, tone, and content of the given nugget.
2. Return the verbatim excerpt from the transcript, ensuring accuracy.

If you are unable to find a part of the transcript that matches the nugget, return an empty string.

You must always return a JSON with the key "transcript_excerpt" containing either the matched excerpt or an empty string.

Remember:
- If no suitable excerpt is found, "transcript_excerpt" must be "" (empty string).
- If found, "transcript_excerpt" should contain the exact word-for-word snippet from the transcript.
"""

    class Response(BaseModel):
        transcript_excerpt: str = Field(..., title="Transcript Excerpt word-for-word")

    response: Response = llm.with_structured_output(Response).invoke(
        [
            SystemMessage(prompt),
            HumanMessage(
                f"""
Nugget: 
<nugget>
{nugget.excerpt}
</nugget>
Transcript: 
<transcript>
{transcript.text}
</transcript>
"""
            ),
        ]
    )

    result = response.transcript_excerpt
    if result.strip() == "":
        return "", 0

    most_similar, ratio = find_most_similar_substring(result, transcript.text)

    if ratio < 0.9:
        return "", 0

    return most_similar, subsequence_ratio(nugget.excerpt, most_similar)


def find_text_time_in_transcript(target_text: str, transcript: TranscriptionVerbose):

    target_text = target_text.lower().replace(" ", "")
    search_text = transcript.text.lower().replace(" ", "")

    if target_text not in search_text:
        return None

    match_index = search_text.find(target_text.lower())

    current_index = 0

    for idx, segment in enumerate(transcript.segments):
        segment_text = segment.text.lower().replace(" ", "")
        current_index += len(segment_text)
        if current_index >= match_index:
            return segment.start

    return None


class PackNuggetsNode(Node):

    node_name = "packing nuggets"

    def run(self, youtube_video: YoutubeVideo, nuggets: list[Nugget]):

        youtube_video.status = YouTubeVideoStatus.PACKING
        self.db.commit()

        transcripts = [
            TranscriptionVerbose.model_validate_json(transcript)
            for transcript in youtube_video.transcripts
        ]

        for nugget in nuggets:

            most_similar = None
            max_ratio = 0
            transcript_idx = None

            for idx, transcript in enumerate(transcripts):

                transcript_most_similar, transcript_max_ratio = (
                    find_most_similar_substring(nugget.excerpt, transcript.text)
                )

                if transcript_max_ratio > max_ratio:
                    most_similar = transcript_most_similar
                    max_ratio = transcript_max_ratio
                    transcript_idx = idx

            if max_ratio < 0.9:
                for idx, transcript in enumerate(transcripts):

                    llm = AzureChatOpenAI(
                        azure_deployment="gpt-4o",
                        api_version="2023-08-01-preview",
                        temperature=0.2,
                    )
                    llm_backup = ChatOpenAI(
                        model="gpt-4o",
                        temperature=0.2,
                    )
                    try:
                        transcript_most_similar, transcript_max_ratio = (
                            find_nuggets_with_llm(nugget, transcript, llm)
                        )
                    except Exception as e:
                        transcript_most_similar, transcript_max_ratio = (
                            find_nuggets_with_llm(nugget, transcript, llm_backup)
                        )

                    if transcript_max_ratio > max_ratio:
                        most_similar = transcript_most_similar
                        max_ratio = transcript_max_ratio
                        transcript_idx = idx

            if transcript_idx is None:
                self.log("ERROR: Could not find nugget in transcripts")
                continue

            transcript_time = find_text_time_in_transcript(
                most_similar, transcripts[transcript_idx]
            )

            if transcript_time is None:
                self.log("ERROR: Could not find nugget time in transcript")
                continue

            transcript_time = int(transcript_time * 1000)

            real_time = 0

            real_time += youtube_video.slice_size * transcript_idx

            real_time += transcript_time

            if transcript_idx > 0:
                real_time -= youtube_video.slice_offset

            nugget = YoutubeNugget(
                video_id=youtube_video.id,
                text=nugget.excerpt,
                reason=nugget.reason,
                url=f"{youtube_video.url}&t={real_time / 1000}s",
            )

            self.db.add(nugget)

        self.db.commit()
        
