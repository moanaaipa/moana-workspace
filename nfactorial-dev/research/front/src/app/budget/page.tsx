'use client';

import { useState, useEffect } from 'react';
import { useAuth } from '@clerk/nextjs';
import Header from '@/components/main-header';
import BudgetUploadForm from '@/components/ui/budget-upload';
import { toast } from '@/hooks/use-toast';
import backendApiInstance from '@/services';
import { Button } from '@/components/ui/button';
import DeleteSourcesButton from '@/components/delete-sources-button';
import MarkdownRenderer from '@/components/markdown-renderer';
import { Loader2, X, FileText } from 'lucide-react';
import StripeSubscribeButton from '@/components/stripe-subscription-button';
import { truncateFileName } from '@/lib/utils';

const BUDGET_PRICE_ID =
  process.env.NODE_ENV == 'production'
    ? 'price_1QoMojGMELJF59fVKFIzxx9o'
    : 'price_1QoL64GMELJF59fVKO4iVLoo';

interface FileComponentProps {
  file: File;
  onRemove: () => void;
}

const FileComponent: React.FC<FileComponentProps> = ({ file, onRemove }) => {
  const maxWidth = 128;

  const truncatedName = truncateFileName(file.name, maxWidth, maxWidth - 44);
  return (
    <div
      className={`flex items-center gap-2 bg-[#25262B] px-3 py-1.5 rounded-full max-w-[${maxWidth}px]`}
    >
      <div className='h-4 w-4 flex items-center justify-center flex-shrink-0'>
        <FileText className='h-4 w-4 text-yellow-400' />
      </div>
      <span
        className='text-sm text-[#C1C2C5] truncate relative'
        style={{ maxWidth: `${maxWidth - 44}px` }}
        title={file.name}
      >
        {truncatedName}
      </span>
      <button
        className='text-[#909296] hover:text-white'
        onClick={onRemove}
      >
        <X className='h-4 w-4' />
      </button>
    </div>
  );
};

const BudgetPage = () => {
  const [files, setFiles] = useState<File[]>([]);
  const [budgetId, setBudgetId] = useState<string | null>(null);
  const [insights, setInsights] = useState<string | null>(null);
  const [eta, setEta] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(false);
  const [statusMessage, setStatusMessage] = useState<string | null>(null);
  const { getToken } = useAuth();

  const handleDownloadReport = async () => {
    try {
      const token = await getToken({ template: 'base', leewayInSeconds: 300 });
      if (!token) throw new Error('Authentication token is required.');

      const downloadResponse = await backendApiInstance.post(
        '/api/budget/download',
        {
          budget_id: budgetId,
          type: 'excel',
        },
        {
          headers: { Authorization: `Bearer ${token}` },
          responseType: 'blob',
        }
      );

      const blob = new Blob([downloadResponse.data], {
        type: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
      });
      const url = window.URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = url;
      link.download = 'budget.xlsx';
      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);

      toast({
        title: 'Your Budget is Ready',
        description: 'Check your Downloads folder',
      });

      await backendApiInstance.post(
        '/api/budget/delete',
        {
          budget_id: budgetId,
        },
        {
          headers: { Authorization: `Bearer ${token}` },
        }
      );
    } catch (error: any) {
      toast({
        title: 'Download Failed',
        description: 'Unable to download your budget. Please try again.',
        variant: 'destructive',
      });
    } finally {
      setIsLoading(false);
      setFiles([]);
      setBudgetId(null);
      setEta(null);
      setStatusMessage(null);
    }
  };

  const getBudgetStatus = async () => {
    if (!budgetId) {
      return false;
    }

    try {
      const token = await getToken({ template: 'base', leewayInSeconds: 300 });
      if (!token) throw new Error('Authentication token is required.');

      const response = await backendApiInstance.get(
        '/api/budget/status/' + budgetId,
        {
          headers: { Authorization: `Bearer ${token}` },
        }
      );

      if (response.data.status) {
        setStatusMessage(response.data.status);
      }

      if (response.data.status === 'Downloading the report') {
        setInsights(response.data.insights);
        handleDownloadReport();
        return false;
      } else {
        return true;
      }
    } catch (error: any) {
      console.error('Error fetching status:', error.message);
      toast({
        title: 'Error',
        description: 'Please try again later',
        variant: 'destructive',
      });
      return false;
    }
  };

  const proceed = async () => {
    try {
      setIsLoading(true);
      setStatusMessage(null);
      setBudgetId(null);
      setEta(null);
      const token = await getToken({ template: 'base', leewayInSeconds: 300 });
      if (!token) throw new Error('Authentication token is required.');

      const fileFormData = new FormData();
      files.forEach((file) => {
        fileFormData.append('files', file);
      });

      const response = await backendApiInstance.post(
        '/api/budget/upload',
        fileFormData,
        {
          headers: {
            'Content-Type': 'multipart/form-data',
            Authorization: `Bearer ${token}`,
          },
        }
      );

      if (response.data.status !== 'ok') {
        throw new Error('Something went wrong');
      }

      setBudgetId(response.data.budget_id);
      setEta(response.data.eta);
    } catch (error: any) {
      console.error('Error uploading:', error.message);
      setIsLoading(false);

      if (error.response?.status === 402) {
        toast({
          title: 'Limit Reached',
          description: (
            <div className='space-y-2'>
              <p>Payment required.</p>
              <StripeSubscribeButton
                priceId={BUDGET_PRICE_ID}
                className='w-full'
              >
                Buy budget analysis for $1.99
              </StripeSubscribeButton>
            </div>
          ),
          variant: 'destructive',
        });
      } else {
        toast({
          title: 'Error',
          description: `${error.response.data.detail.message}`,
          variant: 'destructive',
        });
      }
    }
  };

  useEffect(() => {
    const checkBudgetStatus = async () => {
      while (true) {
        const result = await getBudgetStatus();
        if (!result) {
          break;
        }
        await new Promise((resolve) => setTimeout(resolve, 5000));
      }
    };
    checkBudgetStatus();
  }, [budgetId]);

  return (
    <div className='min-h-screen flex flex-col flex-grow overflow-hidden'>
      <Header title='Yearly Budget Review' />
      <main
        className={
          'flex flex-grow flex-col items-center overflow-auto bg-background h-[90vh] p-4 w-full ' +
          (insights ? '' : 'justify-center')
        }
      >
        {insights ? (
          <div className='container space-y-4 max-w-lg flex flex-col items-center'>
            <div className='bg-slate-50 rounded p-4 text-base text-black font-normal not-italic font-serif'>
              <MarkdownRenderer content={insights} />
            </div>
            <Button
              onClick={() => {
                setInsights(null);
              }}
              size='lg'
              className='w-full h-14'
            >
              Go to Home
            </Button>
          </div>
        ) : (
          <div className='container space-y-4 max-w-xs flex flex-col items-center'>
            <BudgetUploadForm
              files={files}
              setFiles={setFiles}
            />

            {files.length > 0 && (
              <div className='flex flex-col gap-4 w-full'>
                <div className='flex justify-between items-center'>
                  <h2 className='text-[#909296] text-xl'>
                    Bank Statements ({files.length})
                  </h2>
                  <DeleteSourcesButton
                    setFiles={setFiles}
                    setLinks={() => {}}
                  />
                </div>

                {/* Files Section */}
                {files.length > 0 && (
                  <div className='space-y-2'>
                    <div className='relative'>
                      <div className='flex flex-wrap gap-2 max-h-20 overflow-y-auto relative'>
                        {files.map((file, index) => (
                          <FileComponent
                            key={index}
                            file={file}
                            onRemove={() => {
                              setFiles(files.filter((_, i) => i !== index));
                            }}
                          />
                        ))}
                      </div>
                    </div>
                  </div>
                )}
              </div>
            )}

            {files.length > 0 && (
              <Button
                onClick={() => {
                  proceed();
                }}
                disabled={isLoading}
                size='lg'
                className='w-full h-14'
              >
                {isLoading ? (
                  <>
                    <Loader2 className='mr-2 h-4 w-4 animate-spin' />
                    <div>{statusMessage ?? 'Processing'}</div>
                  </>
                ) : (
                  'Proceed'
                )}
              </Button>
            )}

            {eta ? (
              <p className='text-muted-foreground text-center'>
                It will take about {eta}. We will send you an email.
              </p>
            ) : (
              <p className='text-muted-foreground text-center'>
                We do not store your data
              </p>
            )}
          </div>
        )}
      </main>
    </div>
  );
};

export default BudgetPage;
