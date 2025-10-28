from io import BytesIO

import requests
from core.config import config
from graphs.base import Node
from models import Agent, File, FileType
from models.agent import Status
from openai import OpenAI
from core.posthog_log import posthog_log as posthog

class RAGNode(Node):
    
    node_name = "upload to rag"
    
    def get_model(self):
        return OpenAI(api_key=config.OPENAI_API_KEY)
    
    def download_and_prepare_webfile(self, url: str, content: str) -> BytesIO:
        """
        Downloads a webfile, determines its content type, and prepares a BytesIO stream for upload.
        If the file type is not supported, creates a temporary .txt file from the content.
        """
        
        CONTENT_TYPE_TO_EXTENSION = {
            'application/pdf': 'pdf',
            'text/plain': 'txt',
            'application/msword': 'doc',
            'application/vnd.openxmlformats-officedocument.wordprocessingml.document': 'docx',
            'text/x-tex': 'tex',
            'application/json': 'json',
            # Add other supported content types here... Check them out here: https://platform.openai.com/docs/assistants/tools/file-search/supported-files
        }
        
        try:
            # Send a HEAD request to get the content type
            response = requests.head(url, allow_redirects=True, timeout=10)
            content_type = response.headers.get('Content-Type')
            
            # Check if the content type is supported
            if content_type in CONTENT_TYPE_TO_EXTENSION:
                # Supported content type, process normally
                response = requests.get(url, stream=True, timeout=10)
                response.raise_for_status()

                file_stream = BytesIO(response.content)
                file_name = url.split("/")[-1].split("?")[0]
                extension = CONTENT_TYPE_TO_EXTENSION[content_type]

                # Add extension if not present in the file name
                if not file_name.endswith(f".{extension}"):
                    file_name += f".{extension}"

                file_stream.name = file_name
                print(f"Prepared stream for {file_name} with content type {content_type}")
                posthog.capture("rag_node", "Webfile Prepared", {
                    "url": url,
                    "file_name": file_name,
                    "content_type": content_type
                })

                return file_stream

            else:
                # Unsupported content type, fall back to creating a .txt file
                print(f"Unsupported content type for URL {url}: {content_type}. Falling back to .txt")
                
                # Create a temporary .txt file with the webfile content
                file_stream = BytesIO(content.encode('utf-8'))
                stream_name = url.split('/')[-1].split('?')[0]
                if not stream_name:
                    stream_name = url.split('/')[-2].split('?')[0]
                file_stream.name = f"{stream_name}.txt"
                print(f"Created .txt stream for {url}")
                
                return file_stream

        except requests.RequestException as e:
            print(f"Error downloading webfile from {url}: {e}")
            posthog.capture("rag_node", "Webfile Download Error", {
                "url": url,
                "error": str(e)
            })
            return None
    

    def upload_file(self, agent: Agent, file: File):
        client = self.get_model()
        # file_stream = BytesIO(file.file_bytes)
        # gpt supports only text files
        file_stream = BytesIO(file.content.encode('utf-8'))
        file_stream.name = file.file_name + ".txt"

        file_batch = client.beta.vector_stores.file_batches.upload_and_poll(
            vector_store_id=agent.vector_store_id,
            files=[file_stream],
            max_concurrency=8 if config.ENVIRONMENT != "development" else 5,
        )

        print(f"File batch status: {file_batch.status}")
        print(f"File counts in the batch: {file_batch.file_counts}")
        posthog.capture("rag_node", "File Batch Uploaded", {
            "vector_store_id": agent.vector_store_id,
            "status": file_batch.status,
            "file_count": 1
        })

        file_stream.close()
    
    def upload_webfile(self, agent: Agent, webfile: File):
        client = self.get_model()
        webfile_stream = BytesIO(webfile.content.encode('utf-8'))
        webfile_stream.name = webfile.file_name.replace("/", ".") + ".txt"
        print(f"Uploading webfile {webfile_stream.name} to RAG")
        print(f"Webfile content: {webfile_stream.getvalue()[:100]}")
        if webfile_stream:
            file_batch = client.beta.vector_stores.file_batches.upload_and_poll(
                vector_store_id=agent.vector_store_id,
                files=[webfile_stream],
                max_concurrency=8 if config.ENVIRONMENT != "development" else 5,
            )

            print(f"File batch status: {file_batch.status}")
            print(f"File counts in the batch: {file_batch.file_counts}")
            posthog.capture("rag_node", "File Batch Uploaded", {
                "vector_store_id": agent.vector_store_id,
                "status": file_batch.status,
                "file_count": 1
            })

            webfile_stream.close()
        
    def run_impl(self, agent_id: str, file_id: str):
        agent = self.db.query(Agent).filter(Agent.id == agent_id).first()

        if not agent:
            raise ValueError("Agent not found")
        
        # agent.status = Status.RAGGING
        self.db.commit()

        posthog.capture("rag_node", "RAG Process Started", {
            "agent_id": agent_id,
            "status": Status.RAGGING
        })

        if agent.assistant_id is None or agent.vector_store_id is None:
            raise ValueError("Vector strore not found")

        posthog.capture("rag_node", "RAG Process Completed", {
            "agent_id": agent_id,
            "assistant_id": agent.assistant_id,
            "status": agent.status
        })

        # return after refactoring 
        # while len(file_streams) > 100:
        #     # merge two smallest files
        #     # TODO optimize
        #     file_streams = sorted(file_streams, key=lambda x: x.getbuffer().nbytes)
        #     file1 = file_streams.pop(0)
        #     file2 = file_streams.pop(0)
        #     merged_file = BytesIO()
        #     merged_file.write(file1.getvalue())
        #     merged_file.write(file2.getvalue())
        #     merged_file.name = f"{file1.name}_{file2.name}"
        #     file_streams.append(merged_file)

        file = self.db.query(File).filter(File.id == file_id).first()

        if file:
            if file.file_type == FileType.FILE:
                self.upload_file(agent, file)
            if file.file_type == FileType.WEBFILE:
                self.upload_webfile(agent, file)
        # return assistant

    def run(self, agent_id: str, file_id: str):
        try:
            self.run_impl(agent_id, file_id)
        except Exception as e:
            print(f"Error: {e}")
            self.run_impl(agent_id, file_id)