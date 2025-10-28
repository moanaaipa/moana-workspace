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
import { Card, CardContent } from '@/components/ui/card';
import { Table, Users, BarChart2, MessageCircle } from 'lucide-react';

const TableAgentPage = () => {
  const [files, setFiles] = useState<File[]>([]);
  const [links, setLinks] = useState<string[]>([]);
  const [agentCreating, setAgentCreating] = useState(false);

  const rightSidebar = useRightSidebar();
  const { getToken } = useAuth();
  const router = useRouter();

  const examples = [
    {
      title: 'Top VC Funds',
      icon: <Table className='w-6 h-6' />,
      link: '/vc',
      description:
        'Database of 3000+ startups from top VC portfolios. Track investments, industries, and funding rounds.',
      example:
        '{"company": "Stripe", "founded": 2010, "total_funding": "2.2B", "investors": ["Sequoia", "a16z"]}',
    },
    {
      title: 'IOI/ICPC Programmers',
      icon: <Users className='w-6 h-6' />,
      link: '/icpcioi',
      description:
        'Career paths of 500+ international programming competition finalists. Track employment and migration patterns.',
      example:
        '{"name": "John Doe", "competition": "IOI", "medal": "gold", "year": 2019, "current_company": "Google"}',
    },
    {
      title: 'S&P500 companies 2024 financial data',
      icon: <BarChart2 className='w-6 h-6' />,
      link: '/s&p500',
      description:
        'Financial analysis of S&P500 companies based on 2024 earnings reports. Compare metrics and track performance.',
      example:
        '{"ticker": "AAPL", "revenue": "89.5B", "growth": "7.9%", "eps": "1.46"}',
    },
    {
      title: 'YC Companies',
      icon: <Table className='w-6 h-6' />,
      link: '/yc',
      description:
        'Analysis of 5000+ Y Combinator graduates. Explore startup trends, founder backgrounds, and success patterns.',
      example:
        '{"company": "Airbnb", "batch": "W09", "valuation": "75B", "founders": 3}',
    },
  ];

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
          agentType: AgentType.ARTHUR,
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
      <main className='flex-grow px-4 py-8 max-w-6xl mx-auto w-full'>
        <div className='space-y-6'>
          <section className='text-center space-y-3'>
            <h1 className='text-2xl font-bold'>Build Your Table Database</h1>
            <p className='text-gray-600 max-w-xl mx-auto'>
              Upload your files to create a searchable table. Each file
              represents one row in your table. Our agent will analyze your data
              structure and help you query it effectively.
            </p>
          </section>

          <section className='grid grid-cols-2 gap-4 mb-6'>
            {examples.map((example) => (
              <Card
                key={example.title}
                className='hover:shadow-lg transition-shadow'
              >
                <CardContent className='p-4 space-y-3'>
                  <div className='flex items-center space-x-2'>
                    {example.icon}
                    <h3 className='text-lg font-semibold'>{example.title}</h3>
                  </div>
                  <p className='text-sm text-gray-600'>{example.description}</p>
                  <Link
                    href={example.link}
                    className='text-blue-500 hover:underline text-sm'
                  >
                    View example →
                  </Link>
                </CardContent>
              </Card>
            ))}
          </section>

          <section className='max-w-6xl mx-auto'>
            <UploadForm
              files={files}
              setFiles={setFiles}
              links={links}
              setLinks={setLinks}
              handleUpload={handleUploadSources}
              agentCreating={agentCreating}
              agentType={AgentType.ARTHUR}
            />
          </section>
        </div>
      </main>
    </div>
  );
};

export default TableAgentPage;
