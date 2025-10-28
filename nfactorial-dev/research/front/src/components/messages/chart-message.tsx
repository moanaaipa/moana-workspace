import { FC } from 'react';
import Plot from 'react-plotly.js';
import { Avatar, AvatarFallback, AvatarImage } from '../ui/avatar';
import { MessageContainer } from './message-container';

const ChartMessage: FC<{
  content: string;
  messageId?: string;
  language?: string;
}> = ({ content, messageId, language = 'en' }) => {
  let plotlyData: any = null;
  let plotlyLayout: any = null;

  try {
    // Parse the Plotly JSON content
    const chart = JSON.parse(content);
    plotlyData = chart.data;
    plotlyLayout = chart.layout;
  } catch (error) {
    console.error('Failed to parse Plotly chart JSON:', error);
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
            <p>Error rendering chart: Invalid JSON</p>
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
          <Plot
            data={plotlyData}
            layout={plotlyLayout}
            style={{ width: '100%', height: '100%' }}
            config={{ responsive: false, displaylogo: false }}
            useResizeHandler={true}
          />
        </MessageContainer>
      </div>
    </div>
  );
};

export default ChartMessage;
