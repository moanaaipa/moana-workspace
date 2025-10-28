import { useAuth } from '@clerk/nextjs';
import { useCallback, useEffect, useRef, useState } from 'react';
import backendApiInstance from '.';
import type { UserResource } from '@clerk/types';

export interface Option {
  option_id: string;
  option: string;
}

export interface Question {
  question_id: string;
  question: string;
  correct_option_id?: string;
  options: Option[];
}

export interface QuizQuestion {
  quiz_id: string;
  question: Question;
}

export const useQuizQueue = (quizId: string, user: UserResource) => {
  const { getToken } = useAuth();

  const [currentIndex, setCurrentIndex] = useState<number>(0);
  const [questionsMap, setQuestionsMap] = useState<
    Record<number, QuizQuestion>
  >({});
  const [loading, setLoading] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);

  // New states for the current question’s answer
  const [selectedAnswer, setSelectedAnswer] = useState<string | null>(null);
  const [isCorrect, setIsCorrect] = useState<boolean | null>(null);

  // Track which indexes are in flight to avoid duplicate requests
  const inFlightFetches = useRef<Set<number>>(new Set());

  /** Fetch a single question by index. */
  const fetchQuestion = useCallback(
    async (index: number) => {
      if (questionsMap[index] || inFlightFetches.current.has(index)) {
        return;
      }
      inFlightFetches.current.add(index);
      setLoading(true);
      setError(null);

      try {
        const token = await getToken({
          template: 'base',
          leewayInSeconds: 300,
        });
        const response = await backendApiInstance.get<QuizQuestion>(
          `/api/quiz/${quizId}/question?index=${index}`,
          {
            headers: {
              Authorization: `Bearer ${token}`,
            },
          }
        );

        setQuestionsMap((prev) => ({
          ...prev,
          [index]: response.data,
        }));
      } catch (err: any) {
        setError(err?.message || 'Failed to fetch question');
      } finally {
        inFlightFetches.current.delete(index);
        setLoading(false);
      }
    },
    [quizId, getToken, questionsMap]
  );

  /** Preload the next 5 questions. */
  const preloadQuestions = useCallback(async () => {
    for (let i = currentIndex + 1; i <= currentIndex + 5; i++) {
      await fetchQuestion(i);
    }
  }, [currentIndex, fetchQuestion]);

  /** Effect: Fetch current question if missing, then preload. */
  useEffect(() => {
    void fetchQuestion(currentIndex);
    void preloadQuestions();
  }, [currentIndex, fetchQuestion, preloadQuestions]);

  /** Move to the next question. */
  const nextQuestion = useCallback(() => {
    // Reset local answer states before moving on
    setSelectedAnswer(null);
    setIsCorrect(null);

    setCurrentIndex((prev) => prev + 1);
  }, []);

  /**
   * Handle the user clicking an option.
   * - Set `selectedAnswer`
   * - Compare against the question’s `correct_option_id`
   * - Optionally do a POST call to record the attempt on your backend
   */
  const answerQuestion = useCallback(
    async (questionId: string, optionId: string) => {
      setSelectedAnswer(optionId);

      const question = questionsMap[currentIndex]?.question;
      if (question) {
        setIsCorrect(question.correct_option_id === optionId);
      }

      try {
        const token = await getToken({ template: 'base' });

        // Submit the answer to the backend
        const response = await backendApiInstance.post(
          `/api/quiz/${quizId}/submit`,
          {
            question_id: questionId,
            selected_option_id: optionId,
            fullname: user.fullName,
            image_url: user.imageUrl,
          },
          {
            headers: { Authorization: `Bearer ${token}` },
          }
        );

        // Update local state with the API response
        const { is_correct, message } = response.data;

        setIsCorrect(is_correct);

        // Mark the question as answered (local state update)
        setQuestionsMap((prev) => ({
          ...prev,
          [currentIndex]: {
            ...prev[currentIndex],
            isAnswered: true,
          },
        }));
      } catch (err: any) {
        setError(err?.message || 'Failed to submit answer');
      }
    },
    [quizId, getToken, currentIndex, questionsMap]
  );

  /** The current question (if loaded). */
  const currentQuestion = questionsMap[currentIndex];

  return {
    currentQuestion,
    currentIndex,
    loading,
    error,
    nextQuestion,
    answerQuestion,
    selectedAnswer,
    isCorrect,
  };
};
