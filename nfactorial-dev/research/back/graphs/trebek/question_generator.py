from langchain_openai import AzureChatOpenAI
from sqlalchemy import select
from langchain_core.messages import SystemMessage, HumanMessage
from pydantic import BaseModel, Field
from models.file import File
from models.quiz import Quiz
from models.question import Question
from models.option import Option
import uuid

from graphs.base.node import Node

class QuestionsGenerationNode(Node):
    node_name = "questions generator"

    def get_model(self):
        model = AzureChatOpenAI(
            azure_deployment="gpt-4o",
            api_version="2023-08-01-preview",
            temperature=0.2,
        )
        return model

    def run(self, quiz_id: str, file_id: str):
        # Fetch the file and quiz from the database
        file = self.db.execute(select(File).filter_by(id=file_id)).scalars().one()
        quiz = self.db.execute(select(Quiz).filter_by(id=quiz_id)).scalars().one()

        if not file:
            raise ValueError(f"File with ID {file_id} not found.")
        if not quiz:
            raise ValueError(f"Quiz with ID {quiz_id} not found.")

        content = file.content

        # Define the LLM and structured output
        llm = self.get_model()

        class OptionSchema(BaseModel):
            text: str
            is_correct: bool

        class QuestionSchema(BaseModel):
            question_text: str
            options: list[OptionSchema]

        class QuestionsResponse(BaseModel):
            questions: list[QuestionSchema] = Field(..., title="Generated Questions")

        # Prompt to guide the model
        prompt = """
You are an AI assistant designed to generate insightful, multiple-choice questions (MCQs) based on transcripts from podcasts or videos. Your role combines the precision of a quiz creator with the analytical depth of an insights extractor. Here’s how to proceed:

### Task:

1. **Extract Insightful Nuggets:**
    
    - Carefully read the provided transcript.
    - Identify the top 20 most insightful moments or "nuggets" from the transcript. A "nugget" is:
        - A standalone statement with meaningful insights, even without full context.
        - A surprising or counterintuitive idea that challenges common knowledge.
        - A novel connection or analogy that illuminates a familiar topic in a new way.
        - A thought-provoking observation that could shift the listener’s perspective.
    - Polish each nugget to ensure clarity, conciseness, and readability:
        - Remove filler words, stammering, and incomplete thoughts.
        - Maintain the original meaning and tone.
        - Use ellipses (...) to indicate omissions where needed.
2. **Generate Multiple-Choice Questions:**
    - Based on the extracted nuggets, create **multiple-choice questions (MCQs)** that test understanding of the insights.
    - For each nugget:
        - Write the question text clearly and concisely.
        - Provide four answer options:
            - One correct option derived directly from the nugget.
            - Three plausible but incorrect options.
    - Ensure all options are contextually relevant and aligned with the content of the nugget.
3. **Output Format:**
    - Present the nuggets and questions in the following JSON structure:

    ```json
    {
    "questions": [
        {
            "question_text": "hat is the primary reason Epic Games had a conflict with Apple?",
            "options": [
                {"text": "Epic Games bypassed Apple's payment system to avoid the 30% commission", "is_correct": true},
                {"text": "Apple banned Fortnite for inappropriate content", "is_correct": false},
                {"text": "Epic Games wanted to make Fortnite exclusive to Android", "is_correct": false},
                {"text": "Apple acquired a competing game engine", "is_correct": false}
            ]
        }
    ]
    }
    ```
    
Note: Incorporate contextual information. Use the episode name and date provided to create context for each question.
Explicitly include the episode name and/or date in the question text to ensure clarity for the quiz passer.
"""

        # Generate questions
        try:
            response: QuestionsResponse = llm.with_structured_output(QuestionsResponse).invoke(
                [
                    SystemMessage(prompt),
                    HumanMessage(content),
                ]
            )
        except Exception as e:
            raise RuntimeError(f"Failed to generate questions: {str(e)}")

        # Save questions and options to the database, linking them to the quiz
        for question_data in response.questions:
            question = Question(
                id=str(uuid.uuid4()),
                quiz_id=quiz.id,  # Associate the question with the quiz
                question=question_data.question_text
            )
            self.db.add(question)
            self.db.flush()  # Ensure question ID is available for options

            for option_data in question_data.options:
                option = Option(
                    id=str(uuid.uuid4()),
                    question_id=question.id,
                    option=option_data.text,
                    is_correct=option_data.is_correct
                )
                self.db.add(option)

        self.db.commit()

        self.log(f"Generated {len(response.questions)} questions for quiz {quiz_id} from file {file_id}.")

        return f"Generated {len(response.questions)} questions for quiz {quiz_id} from file {file_id}."
