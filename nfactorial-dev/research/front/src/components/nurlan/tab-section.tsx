import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from '@/components/ui/card';
import { CheckCircle, Loader2, MessageCircle } from 'lucide-react';
import { AgentData } from '@/services/agents';

interface PlanStep {
  id: number;
  description: string;
  status: 'waiting' | 'thinking' | 'complete';
  thoughts: string[];
}

interface TabSectionProps {
  agent: AgentData;
  plan: PlanStep[];
}

export default function TabSection({ plan, agent }: TabSectionProps) {
  return (
    <Card className='h-full flex flex-col'>
      <CardHeader>
        <CardDescription>
          {agent.language === 'ru' ? 'Мысли' : 'Thoughts'}
        </CardDescription>
      </CardHeader>
      <CardContent className='overflow-y-auto flex flex-grow mb-6'>
        <ul className='space-y-4'>
          {plan.map((step) => (
            <li
              key={step.id}
              className='space-y-2'
            >
              <div className='flex items-center space-x-3'>
                {step.status === 'complete' && (
                  <CheckCircle className='w-6 h-6 shrink-0 text-green-500 self-start mt-1' />
                )}
                {step.status === 'thinking' && (
                  <Loader2 className='w-6 h-6 shrink-0 text-blue-500 animate-spin self-start mt-1' />
                )}
                {step.status === 'waiting' && (
                  <MessageCircle className='w-6 h-6 shrink-0 text-gray-300 self-start mt-1' />
                )}
                <span className='text-base md:text-sm'>{step.description}</span>
              </div>
              {step.thoughts.length > 0 && (
                <div className='ml-8 text-sm text-gray-600'>
                  {step.thoughts.map((thought, index) => (
                    <div
                      key={index}
                      className='mt-1'
                    >
                      {thought}
                    </div>
                  ))}
                  {step.status === 'thinking' && (
                    <div className='mt-1'>
                      <span className='inline-block animate-pulse'>...</span>
                    </div>
                  )}
                </div>
              )}
            </li>
          ))}
        </ul>
      </CardContent>
    </Card>
  );
}
