'use client';

import * as React from 'react';
import { Info, X } from 'lucide-react';
import { Button } from '@/components/ui/button';
import {
  RightSidebar,
  SidebarContent,
  SidebarGroup,
  SidebarGroupContent,
  SidebarGroupLabel,
  SidebarHeader,
  useRightSidebar,
} from '@/components/ui/right-sidebar';
import {
  Tooltip,
  TooltipProvider,
  TooltipTrigger,
  TooltipContent,
} from '@/components/ui/tooltip';
import SidebarMenuFile from './sidebar-menu-file';
import { SidebarFooter } from '@/components/ui/left-sidebar';
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from '@/components/ui/dialog';
import { FC } from 'react';
import { Source } from '@/services/agents';
import UploadFormDialog from '@/components/upload-form-dialog';

interface ChatSidebarProps {
  systemPrompt: string;
  sources?: Source[];
  agentId: string | null;
  uploadAvailable: boolean;
}

const SourcesSidebar: FC<ChatSidebarProps> = ({
  systemPrompt,
  sources,
  agentId,
  uploadAvailable,
}) => {
  const [isDialogOpen, setIsDialogOpen] = React.useState(false);
  const { setOpen, setOpenMobile } = useRightSidebar();
  return (
    <RightSidebar
      side='right'
      variant='floating'
    >
      <SidebarHeader>
        <div className='h-14 px-4 flex items-center justify-between'>
          <div className='font-semibold'>
            Sources ({sources ? sources.length : 0})
          </div>
          <TooltipProvider>
            <Tooltip>
              <TooltipTrigger asChild>
                <Button
                  variant='ghost'
                  size='icon'
                  onClick={() => {
                    setOpen(false);
                    setOpenMobile(false);
                  }}
                  className='h-8 w-8'
                >
                  <X className='h-4 w-4' />
                </Button>
              </TooltipTrigger>
              <TooltipContent>
                <p>Close Sidebar</p>
              </TooltipContent>
            </Tooltip>
          </TooltipProvider>
        </div>
      </SidebarHeader>
      <SidebarContent>
        {sources && (
          <SidebarGroup>
            <SidebarGroupLabel>Sources</SidebarGroupLabel>
            <SidebarGroupContent>
              {sources.map((source, index) => (
                <SidebarMenuFile
                  source={source}
                  key={index}
                />
              ))}
            </SidebarGroupContent>
          </SidebarGroup>
        )}
        {uploadAvailable && (
          <SidebarGroup>
            <SidebarGroupLabel>Upload</SidebarGroupLabel>
            <SidebarGroupContent>
              <UploadFormDialog agentId={agentId} />
            </SidebarGroupContent>
          </SidebarGroup>
        )}
      </SidebarContent>
      <SidebarFooter className='border-t p-4 space-y-2'>
        <Dialog
          open={isDialogOpen}
          onOpenChange={setIsDialogOpen}
        >
          <DialogTrigger asChild>
            <Button
              variant='outline'
              className='w-full'
              disabled={!systemPrompt}
            >
              <Info className='mr-2 h-4 w-4' />
              System Instructions
            </Button>
          </DialogTrigger>
          <DialogContent className='sm:max-w-[425px]'>
            <DialogHeader>
              <DialogTitle>System Instructions</DialogTitle>
              <DialogDescription>
                These are the instructions for the AI system.
              </DialogDescription>
            </DialogHeader>
            <div className='mt-4 text-sm text-muted-foreground max-h-[300px] overflow-y-auto'>
              {systemPrompt}
            </div>
          </DialogContent>
        </Dialog>
      </SidebarFooter>
    </RightSidebar>
  );
};

export default SourcesSidebar;
