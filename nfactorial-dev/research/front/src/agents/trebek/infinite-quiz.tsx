import { useQuizQueue } from '@/services/quiz';
import {
  Card,
  CardContent,
  CardFooter,
  CardHeader,
  CardTitle,
} from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Alert, AlertDescription } from '@/components/ui/alert';
import { AlertCircle, ChevronRight, Loader2 } from 'lucide-react';
import { cn } from '@/lib/utils';
import type { UserResource } from '@clerk/types';

export default function InfiniteQuiz({
  quizId,
  user,
}: {
  quizId: string;
  user: UserResource;
}) {
  const {
    currentQuestion,
    currentIndex,
    loading,
    error,
    nextQuestion,
    answerQuestion,
    selectedAnswer,
    isCorrect,
  } = useQuizQueue(quizId, user);

  if (loading && !currentQuestion) {
    return (
      <div className='flex h-96 items-center justify-center bg-background'>
        <Loader2 className='h-8 w-8 animate-spin text-primary' />
      </div>
    );
  }

  if (error && !currentQuestion) {
    return (
      <Alert
        variant='destructive'
        className='bg-destructive/15 border-destructive/30'
      >
        <AlertCircle className='h-4 w-4' />
        <AlertDescription className='text-destructive-foreground'>
          {error}
        </AlertDescription>
      </Alert>
    );
  }

  if (!currentQuestion) {
    return (
      <Alert className='bg-muted'>
        <AlertDescription className='text-foreground'>
          No more questions available.
        </AlertDescription>
      </Alert>
    );
  }

  return (
    <div className='p-4'>
      <Card className='w-full max-w-2xl mx-auto'>
        <CardHeader>
          <CardTitle className='text-xl text-zinc-100'>
            Question #{currentIndex + 1}
          </CardTitle>
        </CardHeader>
        <CardContent className='space-y-8'>
          <p className='text-xl text-zinc-100 font-medium whitespace-normal break-words'>
            {currentQuestion.question.question}
          </p>
          <div className='grid gap-4'>
            {currentQuestion.question.options.map((opt) => {
              const isCorrectAnswer =
                currentQuestion.question.correct_option_id === opt.option_id;
              const isSelectedAnswer = selectedAnswer === opt.option_id;

              return (
                <Button
                  key={opt.option_id}
                  variant={isSelectedAnswer ? 'secondary' : 'outline'}
                  className={cn(
                    'h-full w-full justify-start text-left p-6 text-lg whitespace-normal break-words',
                    'hover:text-white',
                    selectedAnswer &&
                      (isCorrectAnswer
                        ? 'bg-[#58CC02] hover:bg-[#4CAF00] text-white border-[#45A800]'
                        : isSelectedAnswer
                          ? 'bg-[#FF4C4C] hover:bg-[#FF6666] text-white border-[#FF1A1A]'
                          : ''),
                    !isCorrectAnswer &&
                      !isSelectedAnswer &&
                      selectedAnswer &&
                      'opacity-50'
                  )}
                  onClick={() =>
                    answerQuestion(
                      currentQuestion.question.question_id,
                      opt.option_id
                    )
                  }
                  disabled={isCorrect !== null}
                >
                  {opt.option}
                </Button>
              );
            })}
          </div>
        </CardContent>
        <CardFooter className='justify-end pt-6'>
          {isCorrect !== null && (
            <Button
              onClick={nextQuestion}
              disabled={loading}
              className='text-lg px-6 py-6'
            >
              {loading ? (
                <Loader2 className='h-5 w-5 animate-spin' />
              ) : (
                <>
                  Next Question
                  <ChevronRight className='ml-2 h-5 w-5' />
                </>
              )}
            </Button>
          )}
        </CardFooter>
      </Card>
    </div>
  );
}
