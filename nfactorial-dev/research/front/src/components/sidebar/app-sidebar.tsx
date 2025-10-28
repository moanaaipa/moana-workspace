'use client';

import { PlusCircleIcon, User, Zap } from 'lucide-react';
import {
  LeftSidebar,
  SidebarContent,
  SidebarFooter,
  SidebarGroup,
  SidebarGroupContent,
  SidebarGroupLabel,
  SidebarHeader,
  SidebarMenu,
  SidebarMenuItem,
  SidebarMenuSkeleton,
  LeftSidebarTrigger,
  useLeftSidebar,
} from '@/components/ui/left-sidebar';
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu';
import { Button } from '@/components/ui/button';
import { Avatar, AvatarFallback, AvatarImage } from '@/components/ui/avatar';
import { AgentData, getAgentsByUser } from '@/services/agents';
import Link from 'next/link';
import { SignOutButton, useAuth, useUser } from '@clerk/nextjs';
import {
  Tooltip,
  TooltipContent,
  TooltipProvider,
  TooltipTrigger,
} from '@/components/ui/tooltip';
import SidebarMenuAgent from './sidebar-menu-agent';
import { useEffect, useState } from 'react';
import { toast } from '@/hooks/use-toast';
import Image from 'next/image';
import { usePathname } from 'next/navigation';
import SidebarMenuUsage from './sidebar-menu-usage';

export function AppSidebar() {
  const leftSidebar = useLeftSidebar();
  const [agents, setAgents] = useState<AgentData[]>([]);
  const [areAgentsLoaded, setAreAgentsLoaded] = useState(false);

  const { isLoaded: isUserLoaded, getToken } = useAuth();
  const { isMobile, setOpenMobile } = useLeftSidebar();
  const pathname = usePathname();
  const { user } = useUser();

  useEffect(() => {
    if (isMobile) {
      setOpenMobile(false);
    }
  }, [pathname, isMobile]);

  const handleAgentUpdated = (agentId: string, newName: string) => {
    setAgents((prevAgents) =>
      prevAgents.map((agent) =>
        agent.id === agentId ? { ...agent, name: newName } : agent
      )
    );
  };

  const handleAgentDeleted = (deletedAgentId: string) => {
    const agent = agents.find((agent) => agent.id === deletedAgentId);
    setAgents((prevAgents) =>
      prevAgents.filter((agent) => agent.id !== deletedAgentId)
    );
    toast({
      title: `Agent ${agent?.name} deleted`,
      description: 'Agent has been successfully deleted',
    });
  };

  useEffect(() => {
    getToken().then((token) => {
      if (!token) return;

      // Load agents
      getAgentsByUser(token).then((agents) => {
        setAgents(agents);
        setAreAgentsLoaded(true);
      });
    });
  }, []);

  return (
    <LeftSidebar className='h-screen w-64 border-r border-border'>
      <SidebarHeader className='flex flex-row justify-between items-center p-4'>
        <Link
          href='/'
          className='flex items-center ml-2'
        >
          <Image
            src='/logo200.png'
            alt='nFactorial AI Logo'
            width={32}
            height={32}
            className='rounded-full'
          />
        </Link>
        <TooltipProvider>
          <Tooltip>
            <TooltipTrigger asChild>
              <LeftSidebarTrigger
                location='sidebar'
                className='w-10 h-10'
                onClick={leftSidebar.toggleSidebar}
              />
            </TooltipTrigger>
            <TooltipContent>
              <p>Close Sidebar</p>
            </TooltipContent>
          </Tooltip>
        </TooltipProvider>
      </SidebarHeader>

      <SidebarContent className='flex flex-col'>
        <SidebarMenu>
          <SidebarMenuItem className='mt-4 flex justify-center items-center'>
            <Button
              asChild
              variant='outline'
              className='w-full mx-4 bg-primary text-primary-foreground hover:bg-primary/90'
            >
              <Link href={`/`}>
                <PlusCircleIcon
                  className='mr-2'
                  width={8}
                  height={8}
                />
                <span>New agent</span>
              </Link>
            </Button>
          </SidebarMenuItem>
          <SidebarMenuItem className='mt-2 flex justify-center items-center'>
            <Button
              asChild
              variant='outline'
              className='w-full mx-4'
            >
              <Link href='/discover'>
                <Zap
                  className='mr-2'
                  width={8}
                  height={8}
                />
                <span>Discover</span>
              </Link>
            </Button>
          </SidebarMenuItem>
        </SidebarMenu>
        <SidebarGroup>
          <SidebarGroupLabel className='px-4 py-2 text-sm font-semibold uppercase tracking-wide text-muted-foreground'>
            Recent agents
          </SidebarGroupLabel>
          <SidebarGroupContent>
            {areAgentsLoaded ? (
              agents.length > 0 ? (
                <SidebarMenu>
                  {agents.map((agent: AgentData) => (
                    <SidebarMenuAgent
                      key={agent.id}
                      agent={agent}
                      recentWorkspace={agent.recentWorkspace}
                      onAgentUpdated={handleAgentUpdated}
                      onAgentDeleted={handleAgentDeleted}
                    />
                  ))}
                </SidebarMenu>
              ) : (
                <p className='px-4 py-2 text-sm text-muted-foreground'>
                  No agents found.
                </p>
              )
            ) : (
              <SidebarMenu>
                {Array.from({ length: 5 }).map((_, index) => (
                  <SidebarMenuItem key={index}>
                    <SidebarMenuSkeleton />
                  </SidebarMenuItem>
                ))}
              </SidebarMenu>
            )}
          </SidebarGroupContent>
        </SidebarGroup>

        <SidebarGroup className='mt-auto'>
          <SidebarGroupContent>
            <SidebarMenu>
              <SidebarMenuUsage />
            </SidebarMenu>
          </SidebarGroupContent>
        </SidebarGroup>
      </SidebarContent>

      <SidebarFooter className='border-t border-border'>
        <SidebarMenu>
          <SidebarMenuItem className='px-4 py-2'>
            <p className='text-sm text-muted-foreground'>
              Contact us at{' '}
              <a
                href='mailto:support@nfactorial.dev'
                className='hover:text-foreground'
              >
                support@nfactorial.dev
              </a>
            </p>
          </SidebarMenuItem>
          <SidebarMenuItem>
            <DropdownMenu>
              <DropdownMenuTrigger asChild>
                <Button
                  variant='ghost'
                  className='w-full justify-start'
                >
                  <Avatar className='h-8 w-8 mr-2'>
                    <AvatarImage
                      src={isUserLoaded ? user?.imageUrl : undefined}
                    />
                    <AvatarFallback>
                      <User className='h-4 w-4' />
                    </AvatarFallback>
                  </Avatar>
                  <span className='flex-grow text-left'>
                    {isUserLoaded ? user?.fullName : 'Loading...'}
                  </span>
                </Button>
              </DropdownMenuTrigger>
              <DropdownMenuContent
                side='top'
                align='start'
                className='w-56'
              >
                <DropdownMenuItem className='w-full'>
                  <SignOutButton>
                    <Button
                      variant='ghost'
                      className='w-full'
                    >
                      Sign out
                    </Button>
                  </SignOutButton>
                </DropdownMenuItem>
              </DropdownMenuContent>
            </DropdownMenu>
          </SidebarMenuItem>
        </SidebarMenu>
      </SidebarFooter>
    </LeftSidebar>
  );
}
