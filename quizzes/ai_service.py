import time
import json
import logging
import re
from django.conf import settings

logger = logging.getLogger(__name__)


class GeminiQuizGenerator:
    """
    Wraps Google Gemini API to generate structured quiz questions.
    Falls back gracefully on failure.
    """

    def __init__(self):
        import google.generativeai as genai
        api_key = settings.GEMINI_API_KEY
        if not api_key:
            raise ValueError('GEMINI_API_KEY is not set in environment variables.')
        genai.configure(api_key=api_key)
        self.model = genai.GenerativeModel(settings.GEMINI_MODEL)
        self.max_retries = settings.AI_MAX_RETRIES
        self.retry_delay = settings.AI_RETRY_DELAY

    def _build_prompt(self, topic: str, count: int, difficulty: str) -> str:
        difficulty_guidance = {
            'easy': 'basic concepts, definitions, and simple recall',
            'medium': 'applied knowledge, understanding, and moderate reasoning',
            'hard': 'advanced analysis, edge cases, and complex reasoning',
        }
        guidance = difficulty_guidance.get(difficulty, 'general knowledge')

        return f"""Generate exactly {count} {difficulty} difficulty quiz questions about "{topic}".
Focus on {guidance}.

Return ONLY a valid JSON array. No markdown, no explanation, just raw JSON.

Format:
[
  {{
    "question": "Question text here?",
    "question_type": "mcq",
    "explanation": "Brief explanation of the correct answer",
    "choices": [
      {{"text": "Option A", "is_correct": false}},
      {{"text": "Option B", "is_correct": true}},
      {{"text": "Option C", "is_correct": false}},
      {{"text": "Option D", "is_correct": false}}
    ]
  }}
]

Rules:
- Each MCQ must have exactly 4 choices with exactly 1 correct answer
- For true_false type: exactly 2 choices ("True"/"False")
- question_type must be "mcq" or "true_false"
- Mix question types for variety
- Do NOT include any text outside the JSON array
"""

    def _parse_response(self, text: str) -> list:
        """Extract JSON from model response robustly."""
        text = text.strip()
        # Strip markdown code fences if present
        text = re.sub(r'^```(?:json)?\n?', '', text)
        text = re.sub(r'\n?```$', '', text)
        text = text.strip()
        return json.loads(text)

    def generate_questions(self, topic: str, count: int, difficulty: str) -> list:
        """
        Generate quiz questions. Returns list of dicts with structure:
        {question, question_type, explanation, choices: [{text, is_correct}]}
        Raises Exception on complete failure.
        """
        prompt = self._build_prompt(topic, count, difficulty)
        last_error = None

        for attempt in range(1, self.max_retries + 1):
            try:
                logger.info(f'[Gemini] Attempt {attempt}/{self.max_retries} for topic="{topic}"')
                response = self.model.generate_content(prompt)
                questions = self._parse_response(response.text)

                if not isinstance(questions, list) or len(questions) == 0:
                    raise ValueError('AI returned empty or non-list response')

                # Validate each question has required fields
                for q in questions:
                    if 'question' not in q or 'choices' not in q:
                        raise ValueError(f'Malformed question: {q}')
                    correct = [c for c in q['choices'] if c.get('is_correct')]
                    if len(correct) != 1:
                        raise ValueError(f'Question must have exactly 1 correct choice, got {len(correct)}')

                logger.info(f'[Gemini] Successfully generated {len(questions)} questions')
                return questions[:count]  # Trim to requested count

            except Exception as e:
                last_error = e
                logger.warning(f'[Gemini] Attempt {attempt} failed: {e}')
                if attempt < self.max_retries:
                    time.sleep(self.retry_delay * attempt)

        raise Exception(f'AI generation failed after {self.max_retries} attempts: {last_error}')
