'use client';

import Header from '@/components/main-header';
import { toast } from '@/hooks/use-toast';
import { AgentType, createAgent } from '@/services/agents';
import { useAuth } from '@clerk/nextjs';
import { useRouter } from 'next/navigation';
import { useState } from 'react';
import { useRightSidebar } from '@/components/ui/right-sidebar';
import backendApiInstance from '@/services';
import UploadForm from '@/agents/recruiter/form';
import { createChat } from '@/services/workspace';
import {
  showWelcomeToast,
  showTrialExpiredToast,
  showLimitReachedToast,
} from '@/components/payment-toasts';

const RECRUITER_PRICE_ID =
  process.env.NODE_ENV == 'production'
    ? 'price_1QpmKfGMELJF59fVIHSTh2zG'
    : 'price_1QpmMaGMELJF59fVFjwEamKG';

const CreateAgentPage = () => {
  const [files, setFiles] = useState<File[]>([]);
  const [links, setLinks] = useState<string[]>([]);
  const [role, setRole] = useState<string>('');
  const [description, setDescription] = useState<string>('');
  const [agentCreating, setAgentCreating] = useState(false);

  const rightSidebar = useRightSidebar();
  const { getToken } = useAuth();
  const router = useRouter();

  const uploadJobDetails = async (agentId: string, token: string) => {
    try {
      await backendApiInstance.post(
        '/api/recruiter',
        {
          agent_id: agentId,
          ideal_candidate_description: description,
          job_description: role,
        },
        {
          headers: {
            Authorization: `Bearer ${token}`,
          },
        }
      );
    } catch (error: any) {
      toast({
        title: 'Произошла ошибка',
        variant: 'destructive',
        description:
          error.response?.data?.detail?.message ||
          error.response?.data?.detail ||
          error.message,
        duration: 5000,
      });
    }
  };

  const handleUploadSources = async () => {
    if (!role || !description) {
      toast({
        title: 'Missing Information',
        description: 'Please fill in all required fields.',
        variant: 'destructive',
      });
      return;
    }

    setAgentCreating(true);
    getToken({ template: 'base', leewayInSeconds: 300 }).then(async (token) => {
      if (token === null)
        throw new Error('Пожалуйста, войдите снова, чтобы загрузить файлы');
      try {
        const agentId = await createAgent({
          files: files,
          links: links,
          token: token,
          agentType: AgentType.RECRUITER,
          language: 'ru',
        });

        await uploadJobDetails(agentId, token);

        const chatId = await createChat(token, agentId);

        router.replace(`/agent/${agentId}/chat/${chatId}`);
      } catch (error: any) {
        if (error.response?.status === 402) {
          const errorData = error.response.data.detail;
          if (errorData.trial_required) {
            showWelcomeToast(RECRUITER_PRICE_ID, 'ru');
          } else if (errorData.trial_expired) {
            showTrialExpiredToast(RECRUITER_PRICE_ID, 'ru');
          } else if (errorData.limit_reached) {
            showLimitReachedToast(RECRUITER_PRICE_ID, 'ru');
          } else {
            toast({
              title: 'Ошибка',
              description: `${error.response.data.detail.message}`,
              variant: 'destructive',
            });
          }
        } else {
          toast({
            title: 'Error',
            variant: 'destructive',
            description:
              error.response?.data?.detail?.message ||
              error.response?.data?.detail ||
              error.message,
            duration: 5000,
          });
        }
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
            role={role}
            setRole={setRole}
            description={description}
            setDescription={setDescription}
          />
          {/* <div className='mt-6 text-center'>
            <p className='text-sm text-[#5C5F66]'>
              Or check out{' '}
              <Link
                href='/discover'
                className='text-blue-500 hover:underline'
              >
                popular agents
              </Link>
            </p>
          </div> */}
        </section>
      </main>
    </div>
  );
};

export default CreateAgentPage;
