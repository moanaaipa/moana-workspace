'use client';

import { useState, useEffect } from 'react';
import { useAuth } from '@clerk/nextjs';
import Header from '@/components/main-header';
import { toast } from '@/hooks/use-toast';
import backendApiInstance from '@/services';
import { Button } from '@/components/ui/button';
import { Loader2 } from 'lucide-react';

const BudgetDownloadPage = ({ params }: { params: { id: any } }) => {
  const budgetId = params.id[0];
  const [isLoading, setIsLoading] = useState(true);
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

      if (downloadResponse.status === 404) {
        toast({
          title: 'Not found',
          description:
            'Check your Downloads folder. You might already have it.',
        });
        setIsLoading(false);
        return;
      }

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

      setIsLoading(false);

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
    }
  };

  useEffect(() => {
    handleDownloadReport();
  }, [budgetId]);

  return (
    <div className='min-h-screen flex flex-col flex-grow overflow-hidden'>
      <Header title='Yearly Budget Review' />
      <main
        className={
          'flex flex-grow flex-col items-center overflow-auto bg-background h-[90vh] p-4 w-full justify-center'
        }
      >
        <div className='container space-y-4 max-w-xs flex flex-col items-center'>
          <Button
            onClick={() => {}}
            disabled={true}
            size='lg'
            className='w-full h-14'
          >
            <>
              {isLoading && <Loader2 className='mr-2 h-4 w-4 animate-spin' />}
              <div>
                {isLoading ? 'Downloading' : 'Check your Downloads folder'}
              </div>
            </>
          </Button>
        </div>
      </main>
    </div>
  );
};

export default BudgetDownloadPage;
