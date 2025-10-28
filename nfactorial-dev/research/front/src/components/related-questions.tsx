import React from 'react';
import { Plus } from 'lucide-react';

interface RelatedQuestionsProps {
  questions: string[];
  onQuestionSelect: (question: string) => void;
  language?: 'en' | 'ru';
}

const RelatedQuestions: React.FC<RelatedQuestionsProps> = ({
  questions,
  onQuestionSelect,
  language = 'en',
}) => {
  const translations = {
    en: {
      related: 'Related questions',
    },
    ru: {
      related: 'Похожие вопросы',
    },
  };

  const t = translations[language];

  return (
    <div className='mt-4'>
      <h3 className='text-lg font-semibold mb-3 flex items-center text-gray-200'>
        <svg
          className='w-5 h-5 mr-2'
          fill='none'
          stroke='currentColor'
          viewBox='0 0 24 24'
          xmlns='http://www.w3.org/2000/svg'
        >
          <path
            strokeLinecap='round'
            strokeLinejoin='round'
            strokeWidth={2}
            d='M9 5l7 7-7 7'
          />
        </svg>
        {t.related}
      </h3>
      <ul className='space-y-2'>
        {questions.map((q, index) => (
          <li key={index}>
            <button
              className='w-full text-left py-2 px-4 flex justify-between items-center text-gray-300 hover:bg-gray-800 transition-colors duration-200'
              onClick={() => onQuestionSelect(q)}
            >
              <span>{q}</span>
              <Plus size={20} />
            </button>
          </li>
        ))}
      </ul>
    </div>
  );
};

export default RelatedQuestions;
