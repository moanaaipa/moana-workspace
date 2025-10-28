'use client';

import * as React from 'react';
import { Dialog, DialogContent, DialogTrigger } from '@/components/ui/dialog';
import { Button } from '@/components/ui/button';
import UploadForm from './upload';
import { useAuth } from '@clerk/nextjs';
import { uploadFiles, uploadLinks } from '@/services/agents';
import { toast } from '@/hooks/use-toast';

interface UploadFormDialogProps {
  agentId: string | null;
}

const UploadFormDialog: React.FC<UploadFormDialogProps> = ({ agentId }) => {
  const [files, setFiles] = React.useState<File[]>([]);
  const [links, setLinks] = React.useState<string[]>([]);
  const [open, setOpen] = React.useState(false);
  const [isUploading, setIsUploading] = React.useState(false);

  const { getToken } = useAuth();

  const handleUploadAdditionalFiles = async () => {
    try {
      const token = await getToken({ template: 'base', leewayInSeconds: 300 });
      if (!token) return;
      if (!agentId) return;
      setIsUploading(true);

      if (links.length > 0) {
        await uploadLinks(agentId, links, {
          token,
        });
      }

      if (files.length > 0) {
        await uploadFiles(agentId, files, {
          token,
        });
      }

      toast({
        title: 'Processing',
        description: 'We started processing your files and links.',
      });
      setFiles([]);
      setLinks([]);
      setIsUploading(false);
      setOpen(false);
    } catch (error: any) {
      console.error(error);
      toast({
        variant: 'destructive',
        title: 'Error',
        description: 'An error occurred while uploading the files.',
      });
    }
  };

  return (
    <Dialog
      open={open}
      onOpenChange={setOpen}
    >
      <DialogTrigger asChild>
        <Button
          variant='outline'
          className='w-full'
        >
          Add sources
        </Button>
      </DialogTrigger>
      <DialogContent className='sm:max-w-[1100px]'>
        <UploadForm
          files={files}
          setFiles={setFiles}
          links={links}
          setLinks={setLinks}
          handleUpload={handleUploadAdditionalFiles}
          agentCreating={isUploading}
        />
      </DialogContent>
    </Dialog>
  );
};

export default UploadFormDialog;
