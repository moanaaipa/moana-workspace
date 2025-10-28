import React from 'react';
import { ScrollArea, ScrollBar } from '@/components/ui/scroll-area';
import { Button } from '@/components/ui/button';
import { Skeleton } from '@/components/ui/skeleton';

interface QuickAction {
  name: string;
  prompt: string;
  icon: string;
}

interface ScrollableQuickActionsProps {
  loading?: boolean;
  quickActions?: QuickAction[];
  onActionClick: (prompt: string) => void;
  language?: string;
}

const ScrollableQuickActions: React.FC<ScrollableQuickActionsProps> = ({
  loading = false,
  quickActions = [],
  onActionClick,
  language = 'en',
}) => {
  const skeletonWidths = [120, 160, 140, 100, 180, 130];

  const ActionButtons = () => {
    const sanitizedActions = Array.isArray(quickActions)
      ? quickActions.filter((action) => action && action.name && action.prompt)
      : [];

    return (
      <>
        {loading ? (
          Array.from({ length: 6 }).map((_, idx) => (
            <Skeleton
              key={idx}
              className='h-9 rounded-full'
              style={{ width: skeletonWidths[idx % skeletonWidths.length] }}
            />
          ))
        ) : sanitizedActions.length > 0 ? (
          sanitizedActions.map((action, idx) => (
            <Button
              key={idx}
              variant='secondary'
              onClick={() => onActionClick(action.prompt)}
              className='rounded-full px-4 py-2 bg-neutral-900 text-neutral-200 hover:bg-neutral-800'
            >
              {action.name + ' ' + action.icon}
            </Button>
          ))
        ) : (
          <p className='text-sm text-muted-foreground'>
            {language === 'ru'
              ? 'Быстрые действия недоступны.'
              : 'No quick actions available.'}
          </p>
        )}
      </>
    );
  };

  return (
    <>
      {/* Desktop view - flex wrapped */}
      <div className='hidden sm:flex flex-wrap gap-3 pb-2'>
        <ActionButtons />
      </div>

      {/* Mobile view - scrollable */}
      <div className='sm:hidden'>
        <ScrollArea className='w-full whitespace-nowrap'>
          <div className='flex space-x-3 pb-2'>
            <ActionButtons />
          </div>
          <ScrollBar orientation='horizontal' />
        </ScrollArea>
      </div>
    </>
  );
};

export default ScrollableQuickActions;
