from models import ZarinaVideo
from graphs.base import Graph, Node
from .transcriber import TransribeVideoNode
from .summarizer import SummarizeVideoNode
# TODO movde to config??
second = 1000
minute = 60 * second
hour = 60 * minute

slice_size = 20 * minute
slice_offset = 5 * second


class ProcessVideoNode(Node):

    node_name = "Processing Nuggets Order"

    def run(self, video: ZarinaVideo):
        self.log(f"Processing video {video.id}")
        
        self.run_node(TransribeVideoNode, video)

        # print("Processing video")


class ProcessVideo(Graph):

    graph_version = "zarina"

    def run(self, video_id: str):
        video = self.db.query(ZarinaVideo).filter_by(id=video_id).one()
        self.run_node(ProcessVideoNode, video)     
        self.run_node(SummarizeVideoNode, video)   
        # send_nuggets_email(youtube_video)


class ProcessUrl(Graph):

    graph_version = "zarina"

    def run(self, url: str, title: str, user_id: str):
        
        if not url:
            raise ValueError("URL is required")

        if not user_id:
            user_id = None
        if not title:
            title = None

        video = ZarinaVideo(
            url=url,
            title=title,
            user_id=user_id,
            slice_size=slice_size,
            slice_offset=slice_offset,
        )

        self.db.add(video)
        self.db.commit()

        return video.id
