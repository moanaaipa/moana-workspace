import { FC, useState } from 'react';
import { MessageContainer } from './message-container';
import { Avatar, AvatarFallback, AvatarImage } from '../ui/avatar';
import { ChevronDown, ChevronUp } from 'lucide-react';
import MarkdownRenderer from '../markdown-renderer';

export const DBQueryMessage: FC<{
  content: string;
  language: string;
  messageId?: string;
}> = ({ content, language, messageId }) => {
  const [isExpanded, setIsExpanded] = useState(false);

  let queries: string[] = [];
  try {
    // Parse the JSON content containing database queries
    queries = JSON.parse(content);
  } catch (error) {
    console.error('Failed to parse DB query JSON:', error);
    return (
      <div className='flex items-start gap-3 mb-4'>
        <Avatar className='w-8 h-8'>
          <AvatarImage
            src='/logo200.png'
            alt='AI Assistant'
          />
          <AvatarFallback>AI</AvatarFallback>
        </Avatar>
        <div className='flex-1 max-w-[80%]'>
          <MessageContainer
            content={content}
            messageId={messageId}
            language={language}
          >
            <p>
              {language === 'ru'
                ? 'Ошибка отображения запросов к базе данных: неверный JSON'
                : 'Error rendering database queries: Invalid JSON'}
            </p>
          </MessageContainer>
        </div>
      </div>
    );
  }

  return (
    <div className='flex items-start gap-3 mb-4'>
      <Avatar className='w-8 h-8'>
        <AvatarImage
          src='/logo200.png'
          alt='AI Assistant'
        />
        <AvatarFallback>AI</AvatarFallback>
      </Avatar>
      <div className='flex-1 max-w-[80%]'>
        <MessageContainer
          content={content}
          messageId={messageId}
          language={language}
        >
          <div className='flex justify-between items-center mb-2'>
            <h3 className='font-medium'>
              {language === 'ru' ? 'Запросы к базе данных' : 'Database Queries'}
            </h3>
            <button
              onClick={() => setIsExpanded(!isExpanded)}
              className='p-1 hover:bg-gray-700 rounded-md transition-colors'
            >
              {isExpanded ? (
                <ChevronUp className='h-4 w-4 text-gray-400' />
              ) : (
                <ChevronDown className='h-4 w-4 text-gray-400' />
              )}
            </button>
          </div>

          {isExpanded ? (
            <div className='space-y-3'>
              {queries.map((query, index) => (
                <div
                  key={index}
                  className='bg-gray-900 rounded-md'
                >
                  <MarkdownRenderer content={`\`\`\`sql\n${query}\n\`\`\``} />
                </div>
              ))}
            </div>
          ) : (
            <p
              className='text-gray-400 text-sm cursor-pointer'
              onClick={() => setIsExpanded(true)}
            >
              {language === 'ru'
                ? `${queries.length} ${queries.length === 1 ? 'запрос' : queries.length >= 2 && queries.length <= 4 ? 'запроса' : 'запросов'} выполнено. Нажмите, чтобы развернуть.`
                : `${queries.length} ${queries.length === 1 ? 'query' : 'queries'} executed. Click to expand.`}
            </p>
          )}
        </MessageContainer>
      </div>
    </div>
  );
};
