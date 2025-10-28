from datetime import datetime
from time import sleep, time
from openai import OpenAI
from graphs.base import Node
from core.config import config

class FileSearchNode(Node):
    
    def get_model(self):
        model = OpenAI(api_key=config.OPENAI_API_KEY)
        return model

    node_name = "file search"

    def send_message_to_gpt_rag(self, user_prompt: str, assistant_id: str, vector_store_id: str, max_retries: int = 2):
        """Send a message to the assistant and get a response, handling citations."""
        
        client = self.get_model()
        
        thread = client.beta.threads.create(
            messages=[{
                "role": "user",
                "content": user_prompt
            }],
            tool_resources={
                "file_search": {
                    "vector_store_ids": [vector_store_id]
                }
            }
        )

        for retry_id in range(max_retries):
            try:
                self.log("RAG query started")

                run = client.beta.threads.runs.create(thread_id=thread.id, assistant_id=assistant_id)

                start_time = time()
                please_wait_sent = False

                while run.status != "completed":
                    run = client.beta.threads.runs.retrieve(thread_id=thread.id, run_id=run.id)
                    
                    if run.status in ["failed", "cancelled", "expired", "requires_action"]:
                        print(f"Run failed: {run.last_error}")
                        raise RuntimeError(str(run.last_error))
                    
                    # Send a waiting message if it takes too long
                    if not please_wait_sent and time() - start_time > 30:
                        please_wait_sent = True
                        self.reply("The query is taking longer than expected. Please wait a moment.")

                    sleep(0.5)

                self.log("RAG query completed")

                    # Retrieve the messages from the completed thread
                messages = client.beta.threads.messages.list(thread_id=thread.id, run_id=run.id).data

                # Access the first message content
                message_content = messages[0].content[0].text
                annotations = message_content.annotations
                citations = []
                for index, annotation in enumerate(annotations):
                    message_content.value = message_content.value.replace(
                        annotation.text, f"[{index}]"
                    )
                    if file_citation := getattr(annotation, "file_citation", None):
                        cited_file = client.files.retrieve(file_citation.file_id)
                        citations.append(f"[{index}]: {cited_file.filename}")
                        

                response = message_content.value + "\n\n" + "\n".join(citations)
                return response.strip()

            except Exception as e:
                if retry_id == 0:
                    self.reply("I'm sorry, I'm having trouble processing your request. Please wait a moment.")
                if retry_id == max_retries - 1:
                    self.reply("I'm sorry, I'm unable to process your request at this time. Please try again later.")
                    raise e
                sleep(1)

    def run(self, query: str, assistant_id: str, vector_store_id: str):
        """Run the RAGNode query process."""
        response = self.send_message_to_gpt_rag(query, assistant_id, vector_store_id)
        return response
