import {
  ColumnDef,
  flexRender,
  getCoreRowModel,
  getSortedRowModel,
  SortingState,
  useReactTable,
} from '@tanstack/react-table';
import {
  TooltipProvider,
  Tooltip,
  TooltipTrigger,
  TooltipContent,
} from '@/components/ui/tooltip';
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table';
import { FC, useEffect, useState } from 'react';
import { Candidate } from './types';
import StatusCell from './status-cell';
import { ChevronRight, Star, Trophy, TrendingUp, Loader2 } from 'lucide-react';
import CircularProgress from '@/components/circular-progress';

const LoadingState = () => (
  <div className='flex items-center space-x-2 text-gray-500'>
    <Loader2 className='w-4 h-4 animate-spin' />
    <span className='text-sm'>Оценка в процессе...</span>
  </div>
);

const generateColumns = (candidates: Candidate[]): ColumnDef<Candidate>[] => {
  if (!candidates || candidates.length === 0) return [];

  return [
    {
      id: 'status',
      header: 'Статус оценки',
      cell: ({ row }) => {
        const status = row.original.status;
        return <StatusCell status={status} />;
      },
    },
    {
      id: 'name',
      header: 'Имя',
      accessorFn: (row) => row.candidate_data?.full_name,
    },
    {
      id: 'current_position',
      header: 'Текущая позиция',
      accessorFn: (row) => row.candidate_data?.current_position,
      cell: ({ row }) => {
        const position = row.original.candidate_data?.current_position;
        if (!position) return null;

        return (
          <TooltipProvider>
            <Tooltip>
              <TooltipTrigger>
                <span className='block truncate w-48'>{position}</span>
              </TooltipTrigger>
              <TooltipContent>
                <p className='w-64'>{position}</p>
              </TooltipContent>
            </Tooltip>
          </TooltipProvider>
        );
      },
    },
    {
      id: 'experience',
      header: 'Опыт',
      accessorFn: (row) => row.candidate_data?.experience_years,
      cell: ({ row }) => {
        const years = row.original.candidate_data?.experience_years;
        if (!years) return null;
        return <span>{years} лет</span>;
      },
    },
    {
      id: 'education',
      header: 'Образование',
      accessorFn: (row) => row.candidate_data?.education,
      cell: ({ row }) => {
        const education = row.original.candidate_data?.education;
        if (!education) return null;

        return (
          <TooltipProvider>
            <Tooltip>
              <TooltipTrigger>
                <span className='block truncate w-48'>{education}</span>
              </TooltipTrigger>
              <TooltipContent>
                <p className='w-64'>{education}</p>
              </TooltipContent>
            </Tooltip>
          </TooltipProvider>
        );
      },
    },
    {
      id: 'location',
      header: 'Местоположение',
      accessorFn: (row) => row.candidate_data?.location,
    },
    {
      id: 'skills',
      header: 'Навыки',
      accessorFn: (row) => row.candidate_data?.skills,
      cell: ({ row }) => {
        const skills = row.original.candidate_data?.skills;
        if (!skills?.length) return null;

        return (
          <TooltipProvider>
            <Tooltip>
              <TooltipTrigger>
                <div className='flex flex-wrap gap-1'>
                  {skills.slice(0, 3).map((skill: string, index: number) => (
                    <span
                      key={index}
                      className='px-2 py-1 text-xs bg-gray-800 rounded-full'
                    >
                      {skill}
                    </span>
                  ))}
                  {skills.length > 3 && (
                    <span className='px-2 py-1 text-xs bg-gray-800 rounded-full'>
                      +{skills.length - 3}
                    </span>
                  )}
                </div>
              </TooltipTrigger>
              <TooltipContent>
                <div className='w-64 flex flex-wrap gap-1'>
                  {skills.map((skill: string, index: number) => (
                    <span
                      key={index}
                      className='px-2 py-1 text-xs bg-gray-800 rounded-full'
                    >
                      {skill}
                    </span>
                  ))}
                </div>
              </TooltipContent>
            </Tooltip>
          </TooltipProvider>
        );
      },
    },
    {
      id: 'bio',
      header: 'О кандидате',
      accessorFn: (row) => row.candidate_data?.short_bio,
      cell: ({ row }) => {
        const bio = row.original.candidate_data?.short_bio;
        if (!bio) return null;

        return (
          <TooltipProvider>
            <Tooltip>
              <TooltipTrigger>
                <span className='block truncate w-48'>{bio}</span>
              </TooltipTrigger>
              <TooltipContent>
                <p className='w-64'>{bio}</p>
              </TooltipContent>
            </Tooltip>
          </TooltipProvider>
        );
      },
    },
    {
      id: 'fit',
      header: 'Соответствие',
      accessorFn: (row) => row.evaluation?.fit_percentage,
      cell: ({ row }) => {
        if (!row.original.evaluation) return <LoadingState />;

        const fitPercentage = row.getValue('fit') as number;
        return (
          <div className='space-y-1 flex items-center'>
            <CircularProgress percentage={fitPercentage} />
          </div>
        );
      },
    },
    {
      id: 'primary_strength',
      header: 'Ключевая сильная сторона',
      accessorFn: (row) => row.evaluation?.primary_strength,
      cell: ({ row }) => {
        if (!row.original.evaluation) return <LoadingState />;
        const strength = row.getValue('primary_strength') as {
          key_strength: string;
          evidence: string;
          impact_potential: string;
        };
        if (!strength) return null;

        return (
          <TooltipProvider>
            <Tooltip>
              <TooltipTrigger>
                <div className='flex items-center space-x-1'>
                  <Star className='w-4 h-4 text-yellow-500' />
                  <span className='truncate w-32'>{strength.key_strength}</span>
                </div>
              </TooltipTrigger>
              <TooltipContent>
                <div className='w-64 space-y-2'>
                  <p>
                    <strong>Сильная сторона:</strong> {strength.key_strength}
                  </p>
                  <p>
                    <strong>Подтверждение:</strong> {strength.evidence}
                  </p>
                  <p>
                    <strong>Потенциал влияния:</strong>{' '}
                    {strength.impact_potential}
                  </p>
                </div>
              </TooltipContent>
            </Tooltip>
          </TooltipProvider>
        );
      },
    },
    {
      id: 'career_progress',
      header: 'Прогресс',
      accessorFn: (row) => row.evaluation?.career_progression,
      cell: ({ row }) => {
        if (!row.original.evaluation) return <LoadingState />;
        const progress = row.getValue('career_progress') as {
          progression_pattern: string;
          learning_rate: string;
          years_per_level: number;
        };
        if (!progress) return null;

        return (
          <TooltipProvider>
            <Tooltip>
              <TooltipTrigger>
                <div className='flex items-center space-x-1'>
                  <TrendingUp className='w-4 h-4 text-blue-500' />
                  <span className='truncate w-32'>
                    {progress.progression_pattern}
                  </span>
                </div>
              </TooltipTrigger>
              <TooltipContent>
                <div className='w-64 space-y-2'>
                  <p>
                    <strong>Паттерн роста:</strong>{' '}
                    {progress.progression_pattern}
                  </p>
                  <p>
                    <strong>Скорость обучения:</strong> {progress.learning_rate}
                  </p>
                  <p>
                    <strong>Лет на уровень:</strong> {progress.years_per_level}
                  </p>
                </div>
              </TooltipContent>
            </Tooltip>
          </TooltipProvider>
        );
      },
    },
    {
      id: 'quality_signals',
      header: 'Достижения',
      accessorFn: (row) => row.evaluation?.quality_signals,
      cell: ({ row }) => {
        if (!row.original.evaluation) return <LoadingState />;
        const signals = row.getValue('quality_signals') as {
          prestige_factors: string[];
          certifications: string[];
          honors_awards: string[];
          impact_examples: string[];
        };
        if (!signals) return null;

        const totalCount =
          signals.prestige_factors.length +
          signals.certifications.length +
          signals.honors_awards.length;

        return (
          <TooltipProvider>
            <Tooltip>
              <TooltipTrigger>
                <div className='flex items-center space-x-1 whitespace-nowrap'>
                  <Trophy className='w-4 h-4 text-purple-500' />
                  <span>{totalCount} достижений</span>
                </div>
              </TooltipTrigger>
              <TooltipContent>
                <div className='w-64 space-y-2 whitespace-nowrap'>
                  {signals.prestige_factors.length > 0 && (
                    <div>
                      <strong>Престижные факторы:</strong>
                      <ul className='list-disc pl-4'>
                        {signals.prestige_factors.map((factor, idx) => (
                          <li key={idx}>{factor}</li>
                        ))}
                      </ul>
                    </div>
                  )}
                  {signals.certifications.length > 0 && (
                    <div>
                      <strong>Сертификаты:</strong>
                      <ul className='list-disc pl-4'>
                        {signals.certifications.map((cert, idx) => (
                          <li key={idx}>{cert}</li>
                        ))}
                      </ul>
                    </div>
                  )}
                  {signals.honors_awards.length > 0 && (
                    <div>
                      <strong>Награды:</strong>
                      <ul className='list-disc pl-4'>
                        {signals.honors_awards.map((award, idx) => (
                          <li key={idx}>{award}</li>
                        ))}
                      </ul>
                    </div>
                  )}
                </div>
              </TooltipContent>
            </Tooltip>
          </TooltipProvider>
        );
      },
    },
    {
      id: 'skills_analysis',
      header: 'Анализ навыков',
      accessorFn: (row) => row.evaluation?.skills_analysis,
      cell: ({ row }) => {
        if (!row.original.evaluation) return <LoadingState />;
        const skillsAnalysis = row.getValue('skills_analysis') as {
          direct_skill_matches: string[];
          transferable_skills: { [key: string]: string };
          learning_potential: string;
        };
        if (!skillsAnalysis) return null;

        const totalMatches =
          skillsAnalysis.direct_skill_matches.length +
          Object.keys(skillsAnalysis.transferable_skills).length;

        return (
          <TooltipProvider>
            <Tooltip>
              <TooltipTrigger>
                <div className='flex items-center space-x-1 whitespace-nowrap'>
                  <span className='px-2 py-1 text-xs bg-gray-800 rounded-full'>
                    {totalMatches} совпадений
                  </span>
                </div>
              </TooltipTrigger>
              <TooltipContent>
                <div className='w-64 space-y-2'>
                  {skillsAnalysis.direct_skill_matches.length > 0 && (
                    <div>
                      <strong>Прямые совпадения:</strong>
                      <div className='flex flex-wrap gap-1'>
                        {skillsAnalysis.direct_skill_matches.map(
                          (skill, idx) => (
                            <span
                              key={idx}
                              className='px-2 py-1 text-xs bg-green-800 rounded-full'
                            >
                              {skill}
                            </span>
                          )
                        )}
                      </div>
                    </div>
                  )}
                  {Object.keys(skillsAnalysis.transferable_skills).length >
                    0 && (
                    <div>
                      <strong>Эквивалентные навыки:</strong>
                      <div className='flex flex-wrap gap-1'>
                        {Object.entries(skillsAnalysis.transferable_skills).map(
                          ([req, equiv], idx) => (
                            <div
                              key={idx}
                              className='flex items-center space-x-1'
                            >
                              <span className='px-2 py-1 text-xs bg-blue-800 rounded-full'>
                                {req}
                              </span>
                              <ChevronRight className='w-3 h-3' />
                              <span className='px-2 py-1 text-xs bg-blue-800 rounded-full'>
                                {equiv}
                              </span>
                            </div>
                          )
                        )}
                      </div>
                    </div>
                  )}
                  <div>
                    <strong>Потенциал обучения:</strong>
                    <p>{skillsAnalysis.learning_potential}</p>
                  </div>
                </div>
              </TooltipContent>
            </Tooltip>
          </TooltipProvider>
        );
      },
    },
    {
      id: 'decision',
      header: 'Решение',
      accessorKey: 'decision',
      cell: ({ row }) => {
        if (!row.original.evaluation) return <LoadingState />;
        const decision = row.original.evaluation.decision as string;
        const colorMap: { [key: string]: string } = {
          'hell yes': 'bg-green-100 text-green-800',
          YES: 'bg-green-50 text-green-700',
          yes: 'bg-green-50 text-green-700',
          NO: 'bg-orange-100 text-orange-800',
          no: 'bg-orange-100 text-orange-800',
          'hell no': 'bg-red-100 text-red-800',
          unknown: 'bg-gray-100 text-gray-800',
        };

        return (
          <span
            className={`px-2 py-1 rounded-full text-xs font-medium whitespace-nowrap ${
              colorMap[decision.toLowerCase()] || ''
            }`}
          >
            {decision.toUpperCase()}
          </span>
        );
      },
    },
    {
      id: 'reasoning',
      header: 'Обоснование',
      accessorKey: 'decision_reasoning',
      cell: ({ row }) => {
        if (!row.original.evaluation) return <LoadingState />;
        const reasoning = row.original.evaluation.decision_reasoning as string;
        if (!reasoning) return null;

        return (
          <TooltipProvider>
            <Tooltip>
              <TooltipTrigger>
                <span className='block truncate w-48'>{reasoning}</span>
              </TooltipTrigger>
              <TooltipContent>
                <p className='w-64'>{reasoning}</p>
              </TooltipContent>
            </Tooltip>
          </TooltipProvider>
        );
      },
    },
  ];
};

interface CandidatesTableProps {
  candidates: Candidate[];
}

const CandidatesTable: FC<CandidatesTableProps> = ({ candidates }) => {
  const [columns, setColumns] = useState<ColumnDef<Candidate>[]>([]);
  const [sorting, setSorting] = useState<SortingState>([]);

  const table = useReactTable({
    data: candidates,
    columns,
    getCoreRowModel: getCoreRowModel(),
    getSortedRowModel: getSortedRowModel(),
    onSortingChange: setSorting,
    state: {
      sorting,
    },
  });

  useEffect(() => {
    setColumns(generateColumns(candidates));
  }, [candidates]);

  return (
    <div className='relative w-full overflow-auto'>
      <Table>
        <TableHeader className='sticky top-0 z-10 bg-background border-b'>
          {table.getHeaderGroups().map((headerGroup) => (
            <TableRow key={headerGroup.id}>
              {headerGroup.headers.map((header) => (
                <TableHead
                  key={header.id}
                  className='bg-background h-12' // Added fixed height for consistency
                >
                  {flexRender(
                    header.column.columnDef.header,
                    header.getContext()
                  )}
                </TableHead>
              ))}
            </TableRow>
          ))}
        </TableHeader>
        <TableBody>
          {table.getRowModel().rows.map((row) => (
            <TableRow key={row.id}>
              {row.getVisibleCells().map((cell) => (
                <TableCell key={cell.id}>
                  {flexRender(cell.column.columnDef.cell, cell.getContext())}
                </TableCell>
              ))}
            </TableRow>
          ))}
        </TableBody>
      </Table>
    </div>
  );
};

export default CandidatesTable;
