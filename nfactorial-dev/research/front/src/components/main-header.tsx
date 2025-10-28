'use client';
import React from 'react';
import { Skeleton } from '@/components/ui/skeleton';
import { LeftSidebarTrigger, useLeftSidebar } from './ui/left-sidebar';
import { RightSidebarTrigger, useRightSidebar } from './ui/right-sidebar';
import { usePathname } from 'next/navigation';
import { AgentType } from '@/services/agents';
import clsx from 'clsx';
import Link from 'next/link';
import Image from 'next/image';

interface AgentHeaderProps {
  title?: string | null;
  name?: string | null;
  headerLink?: string;
  loading?: boolean;
  agentType?: AgentType;
  className?: string;
  rightComponent?: React.ReactNode;
  logoUrl?: string;
}

export default function AgentHeader({
  title,
  name,
  headerLink = '/',
  loading = false,
  agentType = AgentType.FURY,
  className,
  rightComponent,
  logoUrl,
}: AgentHeaderProps) {
  const leftSidebar = useLeftSidebar();
  const rightSidebar = useRightSidebar();
  const pathname = usePathname();

  return (
    <header
      className={clsx(
        'relative flex items-center h-16 border-b border-border',
        className
      )}
    >
      <div className='absolute left-4'>
        <LeftSidebarTrigger
          location='header'
          onClick={leftSidebar.toggleSidebar}
          className='w-10 h-10'
        />
      </div>

      <div className='flex-1 flex flex-col items-center justify-center'>
        {loading ? (
          <>
            <Skeleton className='h-6 w-32 mb-1' /> {/* For title */}
            <Skeleton className='h-4 w-24' /> {/* For name */}
          </>
        ) : (
          <>
            <Link
              href={headerLink}
              className='text-base sm:text-lg md:text-xl font-bold flex items-center gap-2'
              onClick={(e) => {
                e.preventDefault();
                window.location.href = headerLink;
              }}
            >
              {logoUrl && (
                <Image
                  src={logoUrl}
                  alt='Agent Logo'
                  width={24}
                  height={24}
                  className='object-contain w-6 h-6 min-w-[24px] max-w-[24px]'
                  loading='eager'
                  onError={(e) => {
                    const img = e.target as HTMLImageElement;
                    img.style.display = 'none';
                  }}
                />
              )}
              {title}
            </Link>
            {name && (
              <p className='text-xs sm:text-sm md:text-base text-muted-foreground'>
                {name}
              </p>
            )}
          </>
        )}
      </div>

      {agentType === AgentType.OLEG && rightComponent ? (
        <div className='absolute right-4'>{rightComponent}</div>
      ) : pathname.startsWith('/agent') &&
        agentType != AgentType.ARTHUR &&
        agentType != AgentType.NURLAN &&
        agentType != AgentType.RECRUITER ? (
        <div className='absolute right-4'>
          <RightSidebarTrigger
            location='header'
            onClick={rightSidebar.toggleSidebar}
            className='w-10 h-10'
          />
        </div>
      ) : null}
    </header>
  );
}
