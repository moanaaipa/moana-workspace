'use client';

import Header from '@/components/main-header';
import UploadForm from '@/components/upload';
import { toast } from '@/hooks/use-toast';
import { AgentType, createAgent } from '@/services/agents';
import { useAuth } from '@clerk/nextjs';
import { useRouter } from 'next/navigation';
import { useState } from 'react';
import { useRightSidebar } from '@/components/ui/right-sidebar';
import Link from 'next/link';

const CreateQAAgent = () => {
  const [files, setFiles] = useState<File[]>([]);
  const [links, setLinks] = useState<string[]>([]);
  const [agentCreating, setAgentCreating] = useState(false);

  const rightSidebar = useRightSidebar();
  const { getToken } = useAuth();
  const router = useRouter();

  const handleUploadSources = async () => {
    setAgentCreating(true);
    getToken({ template: 'base', leewayInSeconds: 300 }).then(async (token) => {
      if (token === null)
        throw new Error('Please sign in again to upload sources');
      try {
        const agentId = await createAgent({
          files: files,
          links: links,
          token: token,
          agentType: AgentType.FURY,
          language: 'en',
        });
        router.replace('/agent/' + agentId);
      } catch (error: any) {
        toast({
          title: 'Error',
          variant: 'destructive',
          description:
            error.response?.data?.detail?.message ||
            error.response?.data?.detail ||
            error.message,
          duration: 5000,
        });
      } finally {
        setAgentCreating(false);
        rightSidebar.setOpen(true);
      }
    });
  };

  return (
    <div className='min-h-screen flex flex-col flex-grow'>
      <Header />
      <main className='flex flex-grow items-center justify-center'>
        <section className='space-y-4 w-full sm:w-3/4'>
          <UploadForm
            files={files}
            setFiles={setFiles}
            links={links}
            setLinks={setLinks}
            handleUpload={handleUploadSources}
            agentCreating={agentCreating}
          />
          <div className='mt-6 text-center'>
            <p className='text-sm text-gray-600'>
              Or check out{' '}
              <Link
                href='/discover'
                className='text-blue-500 hover:underline'
              >
                popular agents
              </Link>
            </p>
          </div>
        </section>
      </main>
    </div>
  );
};

export default CreateQAAgent;
