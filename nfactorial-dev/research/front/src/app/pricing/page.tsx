import React from 'react';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { PricingCard } from '@/components/pricing-card';
import popularAgents, { PopularAgent } from '@/data/popularAgents';
import {
  Card,
  CardHeader,
  CardTitle,
  CardDescription,
} from '@/components/ui/card';

interface CategoryInfo {
  description: string;
  agents: string[];
  icon: string;
}

interface AgentCategories {
  [key: string]: CategoryInfo;
}

// Group agents by category
const agentCategories: AgentCategories = {
  'Data Analysis': {
    description: 'Specialized tools for analyzing specific data sources',
    agents: ['Data Analyst', 'HR Analyst', 'Kaspi Analyst'],
    icon: '📈',
  },
  'Content Analysis': {
    description: 'Tools for processing and analyzing various content types',
    agents: [
      'YouTube Golden Nuggets',
      'Lecture Notes Generator',
      'AI Sales Assistant',
    ],
    icon: '📝',
  },
  'Document Processing': {
    description: 'Advanced tools for document analysis and management',
    agents: [
      'Recruiter (Screening)',
      'Q&A Research Assistant',
      'Pitch Deck Analyzer',
      'AI Librarian',
    ],
    icon: '📄',
  },
  'Market Research': {
    description: 'Powerful tools for analyzing market data and industry trends',
    agents: [
      'Top VC Funds',
      'YC Companies Database',
      'S&P500 companies 2024 Results',
      'IOI / ICPC Programmers',
    ],
    icon: '📊',
  },
  'Data Organization': {
    description: 'Tools for structuring and querying large datasets',
    agents: ['Table Generator'],
    icon: '🗃️',
  },
};

interface AgentsMap {
  [key: string]: PopularAgent;
}

const agentsMap: AgentsMap = popularAgents.reduce((acc: AgentsMap, agent) => {
  acc[agent.name] = agent;
  return acc;
}, {});

export default function CategorizedPricingPage() {
  return (
    <div className='container mx-auto px-4 py-16'>
      <div className='text-center mb-16'>
        <h1 className='text-4xl font-bold mb-4'>
          AI-Powered Research & Analysis Suite
        </h1>
        <p className='text-muted-foreground max-w-2xl mx-auto'>
          Comprehensive suite of AI tools for business intelligence, research,
          and analysis
        </p>
      </div>

      <Tabs
        defaultValue='Market Research'
        className='max-w-7xl mx-auto'
      >
        <TabsList className='flex items-center justify-evenly h-auto flex-wrap gap-2 p-2 mb-8'>
          {Object.keys(agentCategories).map((category) => (
            <TabsTrigger
              key={category}
              value={category}
              className='px-6 py-2 text-base'
            >
              <span className='mr-2'>{agentCategories[category].icon}</span>
              {category}
            </TabsTrigger>
          ))}
        </TabsList>

        {Object.entries(agentCategories).map(
          ([category, { description, agents }]) => (
            <TabsContent
              key={category}
              value={category}
              className='mt-0'
            >
              <div className='space-y-8'>
                <div className='text-center space-y-4'>
                  <h2 className='text-2xl font-bold'>{category}</h2>
                  <p className='text-muted-foreground max-w-2xl mx-auto'>
                    {description}
                  </p>
                </div>

                <div className='grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6'>
                  {agents.map((agentName) => {
                    const agent = agentsMap[agentName];
                    if (!agent) return null;

                    const plan = {
                      type: 'one-time' as const,
                      name: agent.name,
                      description: agent.description,
                      icon: React.cloneElement(
                        agent.icon as React.ReactElement,
                        {
                          className: 'h-5 w-5 text-primary',
                        }
                      ),
                      price: agent.usage.price,
                      features: agent.features.map((feature) => ({
                        title: feature,
                        included: true,
                      })),
                      targetAudience: agent.targetAudience,
                      priceId: agent.priceId,
                      usage: {
                        trialDays: agent.usage.trialDays,
                        trialLimit: agent.usage.trialLimit,
                        purchaseBlock: agent.usage.purchaseBlock,
                      },
                    };

                    return (
                      <PricingCard
                        key={agent.name}
                        plan={plan}
                      />
                    );
                  })}
                </div>

                {category === 'Data Organization' && (
                  <Card className='mt-8 p-6 bg-muted/50'>
                    <CardHeader>
                      <CardTitle>Why Table Generator?</CardTitle>
                      <CardDescription>
                        The Table Generator is a foundational tool that powers
                        many of our specialized agents. It helps structure and
                        organize data for Market Research tools, Data Analysis
                        solutions, and more. Consider it your Swiss Army knife
                        for data organization!
                      </CardDescription>
                    </CardHeader>
                  </Card>
                )}
              </div>
            </TabsContent>
          )
        )}
      </Tabs>
    </div>
  );
}
