'use client';
import { LinkIcon, Share } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Dialog } from '@radix-ui/react-dialog';
import { FC, useEffect, useState } from 'react';
import {
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog';
import { Switch } from '@/components/ui/switch';
import { Label } from '@/components/ui/label';
import { Input } from '@/components/ui/input';
import { changeAgentVisibility } from '@/services/agents';
import { useAuth } from '@clerk/nextjs';
import { toast } from '@/hooks/use-toast';
import { useRouter } from 'next/navigation';

interface ShareAgentButtonProps {
  agentId: string;
  isShareable: boolean | undefined;
}

const ShareAgentButton: FC<ShareAgentButtonProps> = ({
  agentId,
  isShareable,
}) => {
  // set initial visibility state based on agent data provided from parent component
  const [isPublic, setIsPublic] = useState<boolean>(isShareable || false);
  const [shareDialogOpen, setShareDialogOpen] = useState(false);
  const router = useRouter();
  const { getToken } = useAuth();
  const [isUpdatingVisibility, setIsUpatingVisibility] = useState(false);

  const toggleAgentVisibility = async () => {
    try {
      const token = await getToken({ template: 'base', leewayInSeconds: 300 });
      if (!token) throw new Error('Authentication token not available');

      setIsUpatingVisibility(true);

      const newVisibility = await changeAgentVisibility(
        token,
        agentId,
        !isPublic
      );
      setIsPublic(newVisibility);

      toast({
        title: `Your agent is now ${newVisibility ? 'public' : 'private'}`,
        description: newVisibility
          ? 'Everyone can access your agent and talk to your files'
          : 'Only you can access your agent',
      });
    } catch (error: any) {
      if (error.status === 403) {
        toast({
          title: 'Sharing agent failed',
          description: error.message,
        });
        router.push('/pricing');
      } else {
        toast({
          title: 'Error',
          description:
            'An error occurred while changing the visibility of the agent.',
        });
      }
      console.error('Error changing agent visibility:', error);
    } finally {
      setIsUpatingVisibility(false);
    }
  };

  const copyToClipboard = () => {
    if (agentId && isPublic) {
      const shareLink = `${window.location.origin}/agent/${agentId}`;
      navigator.clipboard.writeText(shareLink);
      toast({
        title: 'Link copied',
        description: 'The agent link has been copied to your clipboard.',
      });
    }
  };

  return (
    <>
      <Button
        variant='ghost'
        size='icon'
        onClick={() => setShareDialogOpen(true)}
      >
        <Share className='h-4 w-4' />
      </Button>
      <Dialog
        open={shareDialogOpen}
        onOpenChange={setShareDialogOpen}
      >
        <DialogContent className='w-[90%] sm:max-w-md mx-auto p-4 sm:p-6'>
          <DialogHeader className='space-y-3'>
            <DialogTitle className='text-lg sm:text-xl font-semibold'>
              {isPublic ? 'Share Agent' : 'Make Agent Shareable'}
            </DialogTitle>
            <DialogDescription className='text-sm sm:text-base'>
              {isPublic
                ? 'Copy the link to share this agent with others.'
                : 'Make this agent shareable to get a link you can share with others.'}
            </DialogDescription>
          </DialogHeader>

          <div className='flex flex-col space-y-4 py-4'>
            <div className='flex items-center space-x-3'>
              <Switch
                id='shareable-switch'
                checked={isPublic || false}
                onCheckedChange={toggleAgentVisibility}
                disabled={isUpdatingVisibility}
                className='data-[state=checked]:bg-primary'
              />
              <Label
                htmlFor='shareable-switch'
                className='text-sm sm:text-base cursor-pointer'
              >
                {isPublic ? 'Agent is shareable' : 'Make agent shareable'}
              </Label>
            </div>

            {isPublic && (
              <div className='space-y-3'>
                <div className='relative'>
                  <Input
                    readOnly
                    value={`${window.location.origin}/agent/${agentId}`}
                    className='pr-24 text-sm h-10 bg-secondary'
                  />
                  <Button
                    onClick={copyToClipboard}
                    className='absolute right-1 top-1 h-8 px-3'
                    size='sm'
                    variant='secondary'
                  >
                    <LinkIcon className='mr-2 h-4 w-4' />
                    <span className='hidden sm:inline'>Copy Link</span>
                    <span className='sm:hidden'>Copy</span>
                  </Button>
                </div>
              </div>
            )}
          </div>

          <DialogFooter className='pt-2 sm:pt-4'>
            <DialogDescription className='text-xs sm:text-sm text-muted-foreground'>
              {isPublic
                ? 'Anyone with this link can access the agent and talk to your files. Disable sharing to revoke access.'
                : "By making this agent shareable, you'll get a link that allows others to access it."}
            </DialogDescription>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </>
  );
};

export default ShareAgentButton;
