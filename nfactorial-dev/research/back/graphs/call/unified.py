from io import BytesIO
import pandas as pd
import json
from pydub import AudioSegment
from openai import OpenAI
from sqlalchemy import and_, func, select
from graphs.base import Graph
from models.call import Call, ScoreEnum
from services.email_service import send_calls_email
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import AzureChatOpenAI
from pydantic import BaseModel, Field, ConfigDict
from typing import List, Dict, Any, Literal
from models.usage import Usage

class AnalysisOutput(BaseModel):
    model_config = ConfigDict(arbitrary_types_allowed=True)
    call_status: Literal["cold", "warm", "hot"]
    questions_answered: bool
    demand_found: bool
    close_chances: int
    call_summary: str
    client_profile: str
    key_points: str
    language_quality: str
    
    # Scoring fields
    greeting_score: ScoreEnum
    needs_analysis_score: ScoreEnum
    solution_presentation_score: ScoreEnum
    objection_handling_score: ScoreEnum
    closing_attempt_score: ScoreEnum
    communication_skills_score: ScoreEnum
    overall_structure_score: ScoreEnum

class UnifiedCallProcessor(Graph):
    node_name = "Call Analysis Processor"
    graph_version = "call_analysis_v3"
    MAX_MEDIA_FILES = 15

    def get_analysis_prompt(self, lang: str = 'en') -> str:
        """Get analysis prompt for the specified language"""
        prompts = {
            'en': """You are an expert Sales Coach and Performance Evaluator. Analyze this sales call transcript and provide ONLY scores in this exact format:

    Initial Contact & Trust Building Score: [0-4]/4
    Pain Point & Motivation Analysis Score: [0-4]/4
    Solution Presentation Score: [0-4]/4
    Objection Handling Score: [0-4]/4
    Closing Attempt Score: [0-4]/4
    Communication Skills Score: [0-4]/4
    Overall Call Structure Score: [0-4]/4

    Rules:
    1. Use ONLY the format above
    2. Each score must be a number from 0 to 4
    3. DO NOT add any additional text, comments, or explanations
    4. DO NOT change the order of the sections
    5. DO NOT add any other sections

    Here is what each score means:
    0 (Missed): Completely absent from the conversation
    1 (Bad): Present but poorly executed
    2 (Not Bad): Average execution, needs improvement
    3 (Good): Well executed with minor areas for improvement
    4 (Excellent): Outstanding execution

    Call Transcript:"""
        }
        return prompts.get(lang, prompts['en'])

    def get_detailed_analysis_prompt(self, lang: str = 'en') -> str:
        """Получить детальный запрос для анализа звонка с пояснениями"""
        prompts = {
            'en': """Вы — эксперт по продажам и анализу звонков. Проведите детальный анализ разговора, указав конкретные наблюдения, сильные и слабые стороны, а также рекомендации по улучшению. Ответ должен быть в формате корректного JSON со следующей структурой:

{
  "greeting_analysis": {
    "observations": "Конкретные примеры из разговора, демонстрирующие этот аспект",
    "strengths": ["2-3 сильных стороны"],
    "weaknesses": ["2-3 слабых стороны"],
    "improvement_suggestions": ["3-4 конкретных рекомендаций по улучшению"]
  },
  "needs_analysis_analysis": {
    // Та же структура
  },
  "solution_presentation_analysis": {
    // Та же структура
  },
  "objection_handling_analysis": {
    // Та же структура
  },
  "closing_attempt_analysis": {
    // Та же структура
  },
  "communication_skills_analysis": {
    // Та же структура
  },
  "overall_structure_analysis": {
    // Та же структура
  },
  "client_profile": {
    "demographics": "Предполагаемая информация о клиенте",
    "needs": ["Выявленные потребности клиента"],
    "pain_points": ["Болевые точки клиента"],
    "motivations": ["Мотивация клиента"],
    "objections": ["Возражения клиента"]
  },
  "call_summary": "Краткое описание разговора (3-5 предложений)",
  "key_points": ["5-7 ключевых моментов разговора"],
  "action_items": ["4-6 конкретных шагов для продавца"],
  "language_quality": {
    "positive_phrases": ["Эффективные фразы"],
    "negative_phrases": ["Фразы, которых следует избегать"],
    "communication_strengths": ["Сильные стороны коммуникации"],
    "communication_improvements": ["Рекомендации по улучшению общения"]
  }
}

Транскрипция звонка:"""
        }
        return prompts.get(lang, prompts['en'])

    def extract_audio_from_bytes(self, video_bytes: bytes) -> bytes:
        """Extract audio from video bytes data"""
        video_buffer = BytesIO(video_bytes)
        video = AudioSegment.from_file(video_buffer)
        audio_buffer = BytesIO()
        video.export(audio_buffer, format="mp3", bitrate="64k")
        return audio_buffer.getvalue()

    def transcribe_audio_bytes(self, audio_bytes: bytes) -> str:
        """Transcribe audio bytes using OpenAI Whisper"""
        client = OpenAI()
        audio_buffer = BytesIO(audio_bytes)
        audio_buffer.name = "audio.mp3"
        
        transcript = client.audio.transcriptions.create(
            file=audio_buffer,
            model="whisper-1",
            response_format="text"
        )
        return transcript

    def analyze_content(self, content: str) -> Dict[str, Any]:
        """Analyze call content using Azure OpenAI for basic scoring"""
        llm = AzureChatOpenAI(
            azure_deployment="gpt-4o",
            api_version="2023-08-01-preview"
        )
        
        response = llm.invoke([
            SystemMessage(content=self.get_analysis_prompt()),
            HumanMessage(content=f"Call Transcript:\n{content}")
        ])
        
        scores = self.parse_llm_response(response.content)
        
        analysis_result = {}
        for key, value in scores.items():
            if isinstance(value, int):
                analysis_result[key] = self.map_score_to_enum(value)
            else:
                analysis_result[key] = value
                
        return analysis_result

    def generate_detailed_analysis(self, content: str) -> Dict[str, Any]:
        """Generate detailed explanations for each assessment area"""
        llm = AzureChatOpenAI(
            azure_deployment="gpt-4o",
            api_version="2023-08-01-preview"
        )
        
        response = llm.invoke([
            SystemMessage(content=self.get_detailed_analysis_prompt()),
            HumanMessage(content=f"Call Transcript:\n{content}")
        ])
        
        try:
            # Parse the JSON response
            detailed_analysis = json.loads(response.content)
            return detailed_analysis
        except json.JSONDecodeError as e:
            print(f"Error decoding JSON from LLM response: {str(e)}")
            # Try to extract JSON if it's embedded in other text
            import re
            json_match = re.search(r'\{.*\}', response.content, re.DOTALL)
            if json_match:
                try:
                    return json.loads(json_match.group(0))
                except:
                    pass
            
            # Return a structured error if we can't parse the JSON
            return {
                "error": "Could not parse detailed analysis",
                "raw_response": response.content[:1000]  # First 1000 chars for debugging
            }

    def parse_llm_response(self, response_content: str) -> Dict[str, Any]:
        """Parse LLM response and extract structured data"""
        scores = {
            "greeting_score": 0,
            "needs_analysis_score": 0,
            "solution_presentation_score": 0,
            "objection_handling_score": 0,
            "closing_attempt_score": 0,
            "communication_skills_score": 0,
            "overall_structure_score": 0
        }
        
        score_mapping = {
            'Initial Contact & Trust Building Score': 'greeting_score',
            'Pain Point & Motivation Analysis Score': 'needs_analysis_score',
            'Solution Presentation Score': 'solution_presentation_score',
            'Objection Handling Score': 'objection_handling_score',
            'Closing Attempt Score': 'closing_attempt_score',
            'Communication Skills Score': 'communication_skills_score',
            'Overall Call Structure Score': 'overall_structure_score'
        }
        
        for line in response_content.split('\n'):
            if not line.strip():
                continue
                
            for prompt, score_key in score_mapping.items():
                if prompt in line:
                    try:
                        score = int(line.split('/')[0].split(':')[1].strip())
                        scores[score_key] = score
                    except (IndexError, ValueError):
                        print(f"Error parsing line: {line}")
                        
        return scores

    def extract_score(self, line: str) -> int:
        """Extract numeric score from line"""
        try:
            import re
            score_match = re.search(r'(\d+)\/4', line)
            if score_match:
                return int(score_match.group(1))
            return 0
        except (IndexError, ValueError) as e:
            print(f"Error extracting score from line '{line}': {str(e)}")
            return 0

    def map_score_to_enum(self, score: int) -> ScoreEnum:
        """Map numeric score to ScoreEnum"""
        score_mapping = {
            0: ScoreEnum.MISSED,
            1: ScoreEnum.BAD,
            2: ScoreEnum.NOT_BAD,
            3: ScoreEnum.GOOD,
            4: ScoreEnum.EXCELLENT
        }
        return score_mapping.get(score, ScoreEnum.MISSED)

    def score_to_number(self, score):
        """Convert ScoreEnum to numeric value"""
        mapping = {
            ScoreEnum.MISSED: 0,
            ScoreEnum.BAD: 1,
            ScoreEnum.NOT_BAD: 2,
            ScoreEnum.GOOD: 3,
            ScoreEnum.EXCELLENT: 4
        }
        if isinstance(score, ScoreEnum):
            return mapping.get(score, 0)
        return score

    def generate_excel_report(self, data: List[Dict]) -> bytes:
        """Generate Excel report from analyzed data"""
        excel_buffer = BytesIO()
        report_data = []
        for item in data:
            row = {
                'ID': item.get('id'),
                'Filename': item.get('original_filename'),
                'Total Score': self.calculate_total_score(item),
                'Initial Contact Score': self.score_to_number(item.get('greeting_score')),
                'Needs Analysis Score': self.score_to_number(item.get('needs_analysis_score')),
                'Solution Presentation Score': self.score_to_number(item.get('solution_presentation_score')),
                'Objection Handling Score': self.score_to_number(item.get('objection_handling_score')),
                'Closing Attempt Score': self.score_to_number(item.get('closing_attempt_score')),
                'Communication Skills Score': self.score_to_number(item.get('communication_skills_score')),
                'Overall Structure Score': self.score_to_number(item.get('overall_structure_score')),
            }
            report_data.append(row)

        df = pd.DataFrame(report_data)
        with pd.ExcelWriter(excel_buffer, engine='openpyxl') as writer:
            df.to_excel(writer, sheet_name="Call Analysis", index=False)

        return excel_buffer.getvalue()

    def calculate_total_score(self, item: Dict) -> int:
        """Calculate total score from individual scores"""
        score_fields = [
            'greeting_score',
            'needs_analysis_score',
            'solution_presentation_score',
            'objection_handling_score',
            'closing_attempt_score',
            'communication_skills_score',
            'overall_structure_score'
        ]
        
        total = 0
        for field in score_fields:
            score = item.get(field)
            if isinstance(score, ScoreEnum):
                score_value = {
                    ScoreEnum.MISSED: 0,
                    ScoreEnum.BAD: 1,
                    ScoreEnum.NOT_BAD: 2,
                    ScoreEnum.GOOD: 3,
                    ScoreEnum.EXCELLENT: 4
                }.get(score, 0)
                total += score_value
        
        return total

    def run(self, call_id: str):
        """Main processing method"""
        model = self.db.execute(select(Call).where(Call.id == call_id)).scalars().one()
        processed_data = []

        try:
            if model.input_bytes and model.input_json and isinstance(model.input_json[0], dict):
                # Process media file
                file_info = model.input_json[0]
                
                try:
                    input_bytes = model.input_bytes
                    if file_info['original_filename'].lower().endswith(('.mp4', '.mov', '.avi')):
                        input_bytes = self.extract_audio_from_bytes(input_bytes)
                    
                    # Get transcript and save it directly to the model
                    transcript = self.transcribe_audio_bytes(input_bytes)
                    model.transcription = transcript
                    
                    # Get basic scoring analysis
                    analysis = self.analyze_content(transcript)
                    
                    # Get detailed analysis with explanations
                    detailed_analysis = self.generate_detailed_analysis(transcript)
                    
                    # Update model with analysis results - first the scores
                    model.greeting_score = analysis.get('greeting_score')
                    model.needs_analysis_score = analysis.get('needs_analysis_score')
                    model.solution_presentation_score = analysis.get('solution_presentation_score')
                    model.objection_handling_score = analysis.get('objection_handling_score')
                    model.closing_attempt_score = analysis.get('closing_attempt_score')
                    model.communication_skills_score = analysis.get('communication_skills_score')
                    model.overall_structure_score = analysis.get('overall_structure_score')
                    
                    # Then the detailed explanations
                    model.greeting_analysis = detailed_analysis.get('greeting_analysis')
                    model.needs_analysis_analysis = detailed_analysis.get('needs_analysis_analysis')
                    model.solution_presentation_analysis = detailed_analysis.get('solution_presentation_analysis')
                    model.objection_handling_analysis = detailed_analysis.get('objection_handling_analysis')
                    model.closing_attempt_analysis = detailed_analysis.get('closing_attempt_analysis')
                    model.communication_skills_analysis = detailed_analysis.get('communication_skills_analysis')
                    model.overall_structure_analysis = detailed_analysis.get('overall_structure_analysis')
                    
                    # Additional analysis sections
                    model.client_profile = detailed_analysis.get('client_profile')
                    model.call_summary = detailed_analysis.get('call_summary')
                    model.key_points = detailed_analysis.get('key_points')
                    model.action_items = detailed_analysis.get('action_items')
                    model.language_quality = detailed_analysis.get('language_quality')
                    
                    processed_data.append({
                        'id': 1,
                        'original_filename': file_info['original_filename'],
                        'full_transcript': transcript,
                        **analysis
                    })

                    # Increment usage
                    result = self.db.execute(
                        select(Usage)
                        .where(
                            and_(
                                Usage.user_id == model.user_id,
                                Usage.is_active == True,
                                func.json_extract_path_text(Usage.details, 'agent_type') == 'calls'
                            )
                        )
                    )
                    usage = result.scalars().first()
                    if usage:
                        usage.details["media_uploaded"] = usage.details.get("media_uploaded", 0) + 1
                        self.db.add(usage)

                except Exception as e:
                    model.status = f"Error processing file: {str(e)}"
                    self.db.commit()
                    return

            elif model.input_json:
                # Process text-based input
                for idx, call_data in enumerate(model.input_json, 1):
                    text_content = call_data.get('transcript', str(call_data))
                    
                    # Save transcription
                    model.transcription = text_content
                    
                    # Get basic scoring analysis
                    analysis = self.analyze_content(text_content)
                    
                    # Get detailed analysis with explanations
                    detailed_analysis = self.generate_detailed_analysis(text_content)
                    
                    # Update model with scores
                    model.greeting_score = analysis.get('greeting_score')
                    model.needs_analysis_score = analysis.get('needs_analysis_score')
                    model.solution_presentation_score = analysis.get('solution_presentation_score')
                    model.objection_handling_score = analysis.get('objection_handling_score')
                    model.closing_attempt_score = analysis.get('closing_attempt_score')
                    model.communication_skills_score = analysis.get('communication_skills_score')
                    model.overall_structure_score = analysis.get('overall_structure_score')
                    
                    # Update model with detailed explanations
                    model.greeting_analysis = detailed_analysis.get('greeting_analysis')
                    model.needs_analysis_analysis = detailed_analysis.get('needs_analysis_analysis')
                    model.solution_presentation_analysis = detailed_analysis.get('solution_presentation_analysis')
                    model.objection_handling_analysis = detailed_analysis.get('objection_handling_analysis')
                    model.closing_attempt_analysis = detailed_analysis.get('closing_attempt_analysis')
                    model.communication_skills_analysis = detailed_analysis.get('communication_skills_analysis')
                    model.overall_structure_analysis = detailed_analysis.get('overall_structure_analysis')
                    
                    # Additional analysis sections
                    model.client_profile = detailed_analysis.get('client_profile')
                    model.call_summary = detailed_analysis.get('call_summary')
                    model.key_points = detailed_analysis.get('key_points')
                    model.action_items = detailed_analysis.get('action_items')
                    model.language_quality = detailed_analysis.get('language_quality')
                    
                    processed_data.append({
                        'id': idx,
                        'original_filename': f'call_{idx}',
                        'full_transcript': text_content,
                        **analysis
                    })

            # Generate and save report
            model.output_bytes = self.generate_excel_report(processed_data)
            model.status = "Report ready for download"
            self.db.commit()
            
            # Send notification email
            send_calls_email(model, f"Processed {len(processed_data)} calls")

        except Exception as e:
            print(f"Error in processing: {str(e)}")
            model.status = f"Processing error: {str(e)}"
            self.db.commit()
            raise