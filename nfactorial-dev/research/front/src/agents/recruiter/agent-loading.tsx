import React from 'react';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table';
import Header from '@/components/main-header';
import { AgentType } from '@/services/agents';

const SkeletonRow = () => (
  <TableRow>
    {/* Name */}
    <TableCell>
      <div className='h-4 w-32 bg-muted rounded animate-pulse' />
    </TableCell>
    {/* Position */}
    <TableCell>
      <div className='h-4 w-40 bg-muted rounded animate-pulse' />
    </TableCell>
    {/* Experience */}
    <TableCell>
      <div className='h-4 w-16 bg-muted rounded animate-pulse' />
    </TableCell>
    {/* Location */}
    <TableCell>
      <div className='h-4 w-24 bg-muted rounded animate-pulse' />
    </TableCell>
    {/* Skills */}
    <TableCell>
      <div className='flex flex-wrap gap-1'>
        {[...Array(3)].map((_, i) => (
          <div
            key={i}
            className='h-6 w-16 bg-muted rounded-full animate-pulse'
          />
        ))}
      </div>
    </TableCell>
    {/* Education */}
    <TableCell>
      <div className='h-4 w-20 bg-muted rounded animate-pulse' />
    </TableCell>
    {/* Bio */}
    <TableCell>
      <div className='h-4 w-20 bg-muted rounded animate-pulse' />
    </TableCell>
    {/* Decision */}
    <TableCell>
      <div className='h-6 w-20 bg-muted rounded-full animate-pulse' />
    </TableCell>
    {/* Reasoning */}
    <TableCell>
      <div className='h-4 w-20 bg-muted rounded animate-pulse' />
    </TableCell>
  </TableRow>
);

const RecruiterAgentLoading = () => {
  return (
    <div className='flex flex-col h-screen overflow-hidden w-full'>
      <Header
        name=''
        title='Recruiter'
        headerLink='/recruiter'
        agentType={AgentType.RECRUITER}
      />
      <div className='flex-1 overflow-y-auto bg-background'>
        <div className='container mx-auto py-8'>
          <Card>
            <CardHeader>
              <CardTitle>
                Готовим результаты извлечения и оценки кандидатов...
              </CardTitle>
            </CardHeader>
            <CardContent>
              <div className='rounded-md border'>
                <Table>
                  <TableHeader>
                    <TableRow>
                      <TableHead>Имя</TableHead>
                      <TableHead>Текущая должность</TableHead>
                      <TableHead>Годы опыта</TableHead>
                      <TableHead>Местоположение</TableHead>
                      <TableHead>Навыки</TableHead>
                      <TableHead>Образование</TableHead>
                      <TableHead>Краткая биография</TableHead>
                      <TableHead>Решение</TableHead>
                      <TableHead>Обоснование</TableHead>
                    </TableRow>
                  </TableHeader>
                  <TableBody>
                    {[...Array(5)].map((_, i) => (
                      <SkeletonRow key={i} />
                    ))}
                  </TableBody>
                </Table>
              </div>
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  );
};

export default RecruiterAgentLoading;
