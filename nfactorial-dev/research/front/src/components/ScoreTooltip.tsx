import React from 'react';
import {
  HoverCard,
  HoverCardContent,
  HoverCardTrigger,
} from '@/components/ui/hover-card';
import { Badge } from '@/components/ui/badge';

type ScoreType = string | null;

interface AnalysisData {
  observations?: string;
  strengths?: string[];
  weaknesses?: string[];
  improvement_suggestions?: string[];
}

interface ScoreTooltipProps {
  category: string;
  score: ScoreType;
  analysisData: AnalysisData | null;
}

const scoreDescriptions: Record<string, string> = {
  MISSED: 'Completely absent from the conversation',
  BAD: 'Present but poorly executed',
  NOT_BAD: 'Average execution, needs improvement',
  GOOD: 'Well executed with minor areas for improvement',
  EXCELLENT: 'Outstanding execution',
};

// Map score names to colors
const scoreColors: Record<string, string> = {
  MISSED: 'bg-red-100 text-red-800',
  BAD: 'bg-orange-100 text-orange-800',
  NOT_BAD: 'bg-yellow-100 text-yellow-800',
  GOOD: 'bg-green-100 text-green-800',
  EXCELLENT: 'bg-emerald-100 text-emerald-800',
};

const getNumericScore = (score: ScoreType): number | null => {
  if (!score) return null;

  const scoreMap: Record<string, number> = {
    MISSED: 0,
    BAD: 1,
    NOT_BAD: 2,
    GOOD: 3,
    EXCELLENT: 4,
  };

  return scoreMap[score] !== undefined ? scoreMap[score] : null;
};

const ScoreTooltip: React.FC<ScoreTooltipProps> = ({
  category,
  score,
  analysisData,
}) => {
  const numericScore = getNumericScore(score);
  const badgeColor = score ? scoreColors[score] : 'bg-gray-100 text-gray-800';

  // Format the category name for display
  const formatCategoryName = (name: string): string => {
    return name
      .replace(/_/g, ' ')
      .split(' ')
      .map((word) => word.charAt(0).toUpperCase() + word.slice(1))
      .join(' ');
  };

  return (
    <HoverCard>
      <HoverCardTrigger asChild>
        <div className='flex items-center justify-between cursor-pointer w-full p-3 rounded-lg hover:bg-muted/50 transition-colors'>
          <span className='text-sm font-medium'>
            {formatCategoryName(category)}
          </span>
          <Badge
            variant='secondary'
            className={`ml-2 ${badgeColor}`}
          >
            {numericScore !== null ? numericScore : 'N/A'}/4
          </Badge>
        </div>
      </HoverCardTrigger>
      <HoverCardContent className='w-80 p-4'>
        <div className='space-y-3'>
          <div>
            <h4 className='font-semibold mb-1'>Score: {score || 'N/A'}</h4>
            {score && (
              <p className='text-sm text-muted-foreground'>
                {scoreDescriptions[score]}
              </p>
            )}
          </div>

          {analysisData && (
            <>
              {analysisData.observations && (
                <div>
                  <h5 className='text-sm font-semibold'>Observations</h5>
                  <p className='text-sm text-muted-foreground'>
                    {analysisData.observations}
                  </p>
                </div>
              )}

              {analysisData.strengths && analysisData.strengths.length > 0 && (
                <div>
                  <h5 className='text-sm font-semibold'>Strengths</h5>
                  <ul className='text-sm text-muted-foreground list-disc pl-5 space-y-1'>
                    {analysisData.strengths.map((strength, i) => (
                      <li key={i}>{strength}</li>
                    ))}
                  </ul>
                </div>
              )}

              {analysisData.weaknesses &&
                analysisData.weaknesses.length > 0 && (
                  <div>
                    <h5 className='text-sm font-semibold'>
                      Areas for Improvement
                    </h5>
                    <ul className='text-sm text-muted-foreground list-disc pl-5 space-y-1'>
                      {analysisData.weaknesses.map((weakness, i) => (
                        <li key={i}>{weakness}</li>
                      ))}
                    </ul>
                  </div>
                )}

              {analysisData.improvement_suggestions &&
                analysisData.improvement_suggestions.length > 0 && (
                  <div>
                    <h5 className='text-sm font-semibold'>Suggested Actions</h5>
                    <ul className='text-sm text-muted-foreground list-disc pl-5 space-y-1'>
                      {analysisData.improvement_suggestions.map(
                        (suggestion, i) => (
                          <li key={i}>{suggestion}</li>
                        )
                      )}
                    </ul>
                  </div>
                )}
            </>
          )}

          {!analysisData && (
            <p className='text-sm text-muted-foreground'>
              Maximum possible score is 4 - representing excellent execution of
              this aspect of the sales call.
            </p>
          )}
        </div>
      </HoverCardContent>
    </HoverCard>
  );
};

export default ScoreTooltip;
