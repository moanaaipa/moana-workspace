'use client';

import { FC, useState, useRef, useEffect } from 'react';
import {
  SidebarMenuButton,
  SidebarMenuItem,
  SidebarMenuAction,
} from '@/components/ui/left-sidebar';
import { BotIcon, MoreVertical, Pencil, Trash2, Check, X } from 'lucide-react';
import { AgentData } from '@/services/agents';
import { useRouter } from 'next/navigation';
import { useAuth } from '@clerk/nextjs';
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu';
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
} from '@/components/ui/alert-dialog';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import backendApiInstance from '@/services';

interface SidebarMenuAgentProps {
  agent: AgentData;
  recentWorkspace: {
    id: string;
  };
  onAgentDeleted?: (agentId: string) => void;
  onAgentUpdated?: (agentId: string, newName: string) => void;
}

const SidebarMenuAgent: FC<SidebarMenuAgentProps> = ({
  agent,
  recentWorkspace,
  onAgentDeleted,
  onAgentUpdated,
}) => {
  const router = useRouter();
  const { getToken } = useAuth();
  const [isDeleteDialogOpen, setIsDeleteDialogOpen] = useState(false);
  const [isDeleting, setIsDeleting] = useState(false);
  const [isEditing, setIsEditing] = useState(false);
  const [newName, setNewName] = useState(agent.name);
  const [isUpdating, setIsUpdating] = useState(false);
  const inputRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    if (isEditing && inputRef.current) {
      inputRef.current.focus();
      inputRef.current.select();
    }
  }, [isEditing]);

  const handleAgentClick = () => {
    if (!isEditing) {
      // Navigate to the recent workspace if available
      router.push(
        recentWorkspace
          ? `/agent/${agent.id}/chat/${recentWorkspace.id}`
          : `/agent/${agent.id}`
      );
    }
  };

  const handleEdit = (e: React.MouseEvent) => {
    e.stopPropagation();
    setIsEditing(true);
  };

  const handleDelete = async () => {
    try {
      setIsDeleting(true);
      const token = await getToken({ template: 'base', leewayInSeconds: 300 });
      const response = await backendApiInstance.delete(
        `/api/agent/${agent.id}`,
        {
          headers: { Authorization: `Bearer ${token}` },
        }
      );
      if (response.status === 204) {
        setIsDeleteDialogOpen(false);
        onAgentDeleted?.(agent.id);
      } else {
        throw new Error('Failed to delete agent');
      }
    } catch (error) {
      console.error('Error deleting agent:', error);
    } finally {
      setIsDeleting(false);
    }
  };

  const handleUpdateName = async () => {
    if (newName.trim() === '' || newName === agent.name) {
      setNewName(agent.name);
      setIsEditing(false);
      return;
    }

    try {
      setIsUpdating(true);
      const token = await getToken({ template: 'base', leewayInSeconds: 300 });
      const response = await backendApiInstance.patch(
        `/api/agent/${agent.id}`,
        { name: newName },
        {
          headers: { Authorization: `Bearer ${token}` },
        }
      );
      if (response.status === 204) {
        onAgentUpdated?.(agent.id, newName);
      } else {
        throw new Error('Failed to update agent name');
      }
    } catch (error) {
      console.error('Error updating agent name:', error);
      setNewName(agent.name);
    } finally {
      setIsUpdating(false);
      setIsEditing(false);
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent<HTMLInputElement>) => {
    if (e.key === 'Enter') {
      handleUpdateName();
    } else if (e.key === 'Escape') {
      setNewName(agent.name);
      setIsEditing(false);
    }
  };

  return (
    <>
      <SidebarMenuItem className='group relative'>
        <SidebarMenuButton
          asChild
          onClick={handleAgentClick}
          className='w-full px-2 py-1.5 hover:bg-secondary/50 transition-colors duration-200'
        >
          <div className='flex items-center justify-between w-full min-h-[32px]'>
            <div className='flex items-center gap-2 flex-1 overflow-hidden'>
              <div className='flex-shrink-0 w-5 h-5 flex items-center justify-center'>
                <BotIcon className='w-4 h-4 text-blue-500' />
              </div>
              {isEditing ? (
                <div className='flex items-center gap-1 flex-1 mr-1'>
                  <Input
                    ref={inputRef}
                    value={newName}
                    onChange={(e) => setNewName(e.target.value)}
                    onKeyDown={handleKeyDown}
                    className='h-6 py-0 px-1 text-sm'
                    disabled={isUpdating}
                    onClick={(e) => e.stopPropagation()}
                  />
                  <div className='flex gap-0.5'>
                    <Button
                      variant='ghost'
                      size='sm'
                      className='h-6 w-6 p-0'
                      onClick={(e) => {
                        e.stopPropagation();
                        handleUpdateName();
                      }}
                      disabled={isUpdating}
                    >
                      <Check className='h-3 w-3 text-green-500' />
                    </Button>
                    <Button
                      variant='ghost'
                      size='sm'
                      className='h-6 w-6 p-0'
                      onClick={(e) => {
                        e.stopPropagation();
                        setNewName(agent.name);
                        setIsEditing(false);
                      }}
                      disabled={isUpdating}
                    >
                      <X className='h-3 w-3 text-red-500' />
                    </Button>
                  </div>
                </div>
              ) : (
                <span className='text-sm text-foreground/90 overflow-hidden text-ellipsis whitespace-nowrap'>
                  {agent.name}
                </span>
              )}
            </div>
            {!isEditing && (
              <DropdownMenu>
                <DropdownMenuTrigger asChild>
                  <SidebarMenuAction>
                    <MoreVertical className='h-3 w-3' />
                  </SidebarMenuAction>
                </DropdownMenuTrigger>
                <DropdownMenuContent
                  align='end'
                  side='right'
                  className='w-32'
                >
                  <DropdownMenuItem onClick={handleEdit}>
                    <Pencil className='mr-2 h-3 w-3' />
                    <span className='text-sm'>Edit</span>
                  </DropdownMenuItem>
                  <DropdownMenuItem
                    onClick={(e) => {
                      e.stopPropagation();
                      setIsDeleteDialogOpen(true);
                    }}
                    className='text-destructive focus:text-destructive'
                  >
                    <Trash2 className='mr-2 h-3 w-3' />
                    <span className='text-sm'>Delete</span>
                  </DropdownMenuItem>
                </DropdownMenuContent>
              </DropdownMenu>
            )}
          </div>
        </SidebarMenuButton>
      </SidebarMenuItem>

      {/* Delete Confirmation Dialog */}
      <AlertDialog
        open={isDeleteDialogOpen}
        onOpenChange={setIsDeleteDialogOpen}
      >
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>Delete Agent</AlertDialogTitle>
            <AlertDialogDescription>
              Are you sure you want to delete &quot;{agent.name}&quot;? This
              action cannot be undone.
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel>Cancel</AlertDialogCancel>
            <AlertDialogAction
              onClick={handleDelete}
              className='bg-destructive hover:bg-destructive/90'
              disabled={isDeleting}
            >
              {isDeleting ? 'Deleting...' : 'Delete'}
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </>
  );
};

export default SidebarMenuAgent;
