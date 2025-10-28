import argparse
import logging
import os

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)


class Task:
    """
    Base class for all tasks.
    """
    
    def add_arguments(self, subparsers):
        raise NotImplementedError("Each task must implement the add_arguments method.")

    def run(self, args):
        raise NotImplementedError("Each task must implement the run method.")

class ProcessPitchDesk(Task):
    """
    Task to process a pitch deck.
    """

    def add_arguments(self, subparsers):
        parser = subparsers.add_parser('pitch', help='Process a pitch deck')
        
        parser.add_argument('file_path', help='Path to the pitch deck file')  

        parser.set_defaults(task_class=self)

    def run(self, args):
        print(f"Processing pitch deck at {args.file_path}")
        
        from graphs.morgan.process import ProcessDeckFile

        ProcessDeckFile.invoke(file_path=args.file_path)


class OrderNuggets(Task):

    def add_arguments(self, subparsers):
        parser = subparsers.add_parser('nuggets', help='youtube nuggets')
        
        parser.add_argument('url', help='URL of the youtube video')  
        parser.add_argument('--video_id', help='Video id if you have on parsed', type=str, default="")

        parser.set_defaults(task_class=self)
    
    def run(self, args):
        from graphs.mctube.process import ProcessUrl, PutOrderForNuggets
        
        args_video_id = args.video_id
        if args_video_id:
            video_id = args_video_id
        else:
            video_id = ProcessUrl.invoke(args.url, None)
        print(f"Ordering nuggets for video {video_id}")
        PutOrderForNuggets.invoke(video_id)

class AuditReview(Task):

    def add_arguments(self, subparsers):
        parser = subparsers.add_parser('audit', help='Audit Review')

        parser.add_argument('path', help='Path to the review files')
        parser.add_argument('--question_path', help='Path to the questions file')

        parser.set_defaults(task_class=self)

    def run(self, args):
        """
        Processes the directory of review files and the question file, converting them to bytes
        and passing them to the RequestAuditGraph. Validates that files are PDFs.
        """
        from graphs.audit.process import RequestAuditGraph
        from PyPDF2 import PdfReader
        import mimetypes

        # Convert directory files to bytes
        directory_path = args.path
        if not os.path.isdir(directory_path):
            raise ValueError(f"The provided path '{directory_path}' is not a valid directory.")

        file_bytes_list = []
        for filename in os.listdir(directory_path):
            file_path = os.path.join(directory_path, filename)
            if os.path.isfile(file_path):
                # Validate that the file is a PDF
                mime_type, _ = mimetypes.guess_type(file_path)
                if mime_type != 'application/pdf':
                    logger.warning(f"Skipping non-PDF file: {filename}")
                    continue
                try:
                    # Verify if the PDF is valid
                    with open(file_path, 'rb') as file:
                        PdfReader(file)  # Attempt to read the file to ensure it's a valid PDF
                        file.seek(0)  # Reset the pointer for reading bytes
                        file_bytes_list.append((filename, file.read()))
                except Exception as e:
                    logger.error(f"Failed to process {filename}: {e}")
                    continue

        # Convert question file to bytes along with its name
        question_path = args.question_path
        if not os.path.isfile(question_path):
            raise ValueError(f"The provided question path '{question_path}' is not a valid file.")
        mime_type, _ = mimetypes.guess_type(question_path)
        if mime_type != 'application/pdf':
            raise ValueError(f"The provided question file '{question_path}' is not a valid PDF.")

        try:
            with open(question_path, 'rb') as question_file:
                PdfReader(question_file)  # Validate the question file
                question_file.seek(0)
                question_bytes = question_file.read()
        except Exception as e:
            raise ValueError(f"Failed to process question file: {e}")

        # Pass the file names and contents to the RequestAuditGraph
        RequestAuditGraph.invoke(file_bytes_list, question_bytes)
        
        
class Budget(Task):

    def add_arguments(self, subparsers):
        parser = subparsers.add_parser('budget', help='Budget')
        
        parser.add_argument('action', help='type of action: retry or cleanup')  
        parser.add_argument('--budget_id', help='Budget id to retry', type=str, default="")

        parser.set_defaults(task_class=self)
    
    def run(self, args):
        if args.action == "retry":
            if not args.budget_id:
                print("You must specify --budget_id")
                return
            from graphs.budget.process import ProcessBudget
            ProcessBudget.invoke(args.budget_id)
        elif args.action == "retry_async":
            if not args.budget_id:
                print("You must specify --budget_id")
                return
            from tasks.agent_tasks import process_budget_task
            process_budget_task.delay(args.budget_id)
        elif args.action == "cleanup":
            from tasks.agent_tasks import delete_budget_task
            delete_budget_task()
        else:
            print("Unknown action")

class ZarinaVideo(Task):

    def add_arguments(self, subparsers):
        parser = subparsers.add_parser('zarina', help='Zarina')
        
        parser.add_argument('url', help='video url')  

        parser.set_defaults(task_class=self)
    
    def run(self, args):
        from tasks.agent_tasks import process_zarina_video_task, upload_zarina_video_task
        
        video_id = upload_zarina_video_task(args.url)
        process_zarina_video_task(video_id)
        

def main():
    parser = argparse.ArgumentParser(description='Task Manager')
    subparsers = parser.add_subparsers(dest='task', help='Available tasks')

    tasks = [ProcessPitchDesk(), OrderNuggets(), Budget(), ZarinaVideo(), AuditReview()]

    for task in tasks:
        task.add_arguments(subparsers)

    args = parser.parse_args()

    if hasattr(args, 'task_class'):
        args.task_class.run(args)
    else:
        parser.print_help()

if __name__ == '__main__':
    main()
