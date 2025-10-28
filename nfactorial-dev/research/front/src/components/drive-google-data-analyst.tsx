import React, { useState, useEffect } from 'react';
import { Button } from './ui/button';
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from '@/components/ui/dialog';
import { toast } from '@/hooks/use-toast';
import backendApiInstance from '@/services';
import { useAuth } from '@clerk/nextjs';
import { AgentType, createAgent } from '@/services/agents';
import { authenticate } from '@/services/auth-google';

const OLEG_PRICE_ID =
  process.env.NODE_ENV == 'production'
    ? 'price_1Qx50HGMELJF59fV9kk6ePT2'
    : 'price_1QriQnGMELJF59fVTzw8KpXA';

const GoogleDriving = () => {
  const [oauthToken, setOauthToken] = useState<string | null>(null);
  const [isOpen, setIsOpen] = useState(false);
  const { getToken } = useAuth();

  const handleAuthenticate = async () => {
    try {
      const token = await getToken({ template: 'base', leewayInSeconds: 300 });
      if (!token) throw new Error('Please login again');

      const agentId = await createAgent({
        files: [],
        links: [],
        token: token,
        agentType: AgentType.OLEG,
        language: 'ru',
      });

      await authenticate(token, agentId, OLEG_PRICE_ID);
    } catch (error) {
      console.error('Error in authentication flow:', error);
      toast({
        title: 'Authentication Error',
        description: 'Failed to authenticate with Google.',
        variant: 'destructive',
      });
    }
  };

  return (
    <Dialog
      open={isOpen}
      onOpenChange={setIsOpen}
    >
      <DialogTrigger asChild>
        <Button variant='outline'>Connect Google Drive</Button>
      </DialogTrigger>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>Connect Google Drive</DialogTitle>
          <DialogDescription>
            Authenticate with your Google account to connect Google Drive.
          </DialogDescription>
        </DialogHeader>
        <div className='flex gap-4 mt-4'>
          <Button onClick={handleAuthenticate}>Authenticate with Google</Button>
        </div>
      </DialogContent>
    </Dialog>
  );
};

export default GoogleDriving;
