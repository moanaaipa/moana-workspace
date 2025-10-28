import React from 'react';
import { Badge } from '@/components/ui/badge';
import {
  Tooltip,
  TooltipTrigger,
  TooltipContent,
  TooltipProvider,
} from '@/components/ui/tooltip';
import {
  LeftSidebarTrigger,
  useLeftSidebar,
} from '@/components/ui/left-sidebar';

interface FilteredSourcesHeaderProps {
  totalSources: number;
  filteredSources: number;
  hasActiveFilters: boolean;
}

const FilteredSourcesHeader: React.FC<FilteredSourcesHeaderProps> = ({
  totalSources,
  filteredSources,
  hasActiveFilters,
}) => {
  const leftSidebar = useLeftSidebar();
  return (
    <div className='flex flex-row items-center gap-3'>
      {!leftSidebar.open && (
        <LeftSidebarTrigger onClick={leftSidebar.toggleSidebar} />
      )}
      <h2 className='text-lg font-semibold flex items-center gap-2'>
        {hasActiveFilters ? (
          <TooltipProvider>
            <Tooltip>
              <TooltipTrigger asChild>
                <div className='flex items-center gap-2'>
                  <span>Total</span>
                  <Badge
                    variant={
                      filteredSources === totalSources ? 'secondary' : 'default'
                    }
                    className='px-2 py-0.5'
                  >
                    {filteredSources}/{totalSources}
                  </Badge>
                  <span>{totalSources > 1 ? 'sources' : 'source'}</span>
                </div>
              </TooltipTrigger>
              <TooltipContent>
                <p>
                  Showing {filteredSources} out of {totalSources} sources
                </p>
              </TooltipContent>
            </Tooltip>
          </TooltipProvider>
        ) : (
          <>
            Total {totalSources} {totalSources > 1 ? 'sources' : 'source'}
          </>
        )}
      </h2>
    </div>
  );
};

export default FilteredSourcesHeader;
