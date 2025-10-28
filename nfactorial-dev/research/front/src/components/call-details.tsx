import React, { useEffect, useState } from 'react';
import { useAuth } from '@clerk/nextjs';
import {
  Card,
  CardContent,
  CardHeader,
  CardTitle,
  CardDescription,
  CardFooter,
} from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Progress } from '@/components/ui/progress';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import {
  Accordion,
  AccordionContent,
  AccordionItem,
  AccordionTrigger,
} from '@/components/ui/accordion';
import {
  Download,
  ArrowLeft,
  Calendar,
  BarChart3,
  FileText,
  User,
  ListChecks,
  Loader2,
  AlertCircle,
  Target,
  MessageSquare,
  Book,
  Check,
  VolumeX,
  Info,
  BrainCircuit,
  LayoutList,
  Lightbulb,
  Zap,
  Pen,
} from 'lucide-react';
import { useToast } from '@/hooks/use-toast';
import backendApiInstance from '@/services';
import ScoreTooltip from './ScoreTooltip';

enum ScoreEnum {
  MISSED = 0,
  BAD = 1,
  NOT_BAD = 2,
  GOOD = 3,
  EXCELLENT = 4,
}

interface CallDetailsProps {
  id: string;
  onBack: () => void;
}

interface ClientProfile {
  demographics?: string;
  needs?: string[] | string;
  pain_points?: string[] | string;
  motivations?: string[] | string;
  objections?: string[] | string;
}

interface LanguageQuality {
  positive_phrases?: string[] | string;
  negative_phrases?: string[] | string;
  communication_strengths?: string[] | string;
  communication_improvements?: string[] | string;
}

interface AnalysisDetailItem {
  observations?: string;
  strengths?: string[];
  weaknesses?: string[];
  improvement_suggestions?: string[];
}

interface DetailedCall {
  id: string;
  filename: string;
  status: string;
  created_at: string;
  scores: {
    total: number;
    max_possible: number;
    details: {
      greeting: string | null;
      needs_analysis: string | null;
      solution_presentation: string | null;
      objection_handling: string | null;
      closing_attempt: string | null;
      communication_skills: string | null;
      overall_structure: string | null;
    };
  };
  analysis: {
    transcript: string | null;
    call_summary: string | null;
    client_profile: ClientProfile | null;
    key_points: string[] | string | null;
    action_items: string[] | string | null;
    language_quality: LanguageQuality | null;
  };
  detailed_analysis: {
    greeting: AnalysisDetailItem | null;
    needs_analysis: AnalysisDetailItem | null;
    solution_presentation: AnalysisDetailItem | null;
    objection_handling: AnalysisDetailItem | null;
    closing_attempt: AnalysisDetailItem | null;
    communication_skills: AnalysisDetailItem | null;
    overall_structure: AnalysisDetailItem | null;
    [key: string]: AnalysisDetailItem | null;
  };
}

const formatDate = (dateString: string) => {
  if (!dateString) return 'Unknown date';

  return new Intl.DateTimeFormat('default', {
    day: 'numeric',
    month: 'short',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  }).format(new Date(dateString));
};

const statusConfig: Record<string, { color: string; label: string }> = {
  'Report ready for download': { color: 'bg-green-500', label: 'Completed' },
  'Processing started': { color: 'bg-blue-500', label: 'Processing' },
  'Queued for processing': { color: 'bg-yellow-500', label: 'Queued' },
  Failed: { color: 'bg-red-500', label: 'Failed' },
};

const CallDetails: React.FC<CallDetailsProps> = ({ id, onBack }) => {
  const [call, setCall] = useState<DetailedCall | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const { getToken } = useAuth();
  const { toast } = useToast();

  useEffect(() => {
    const fetchCallDetails = async () => {
      try {
        setIsLoading(true);
        const token = await getToken({
          template: 'base',
          leewayInSeconds: 300,
        });
        if (!token) throw new Error('Authentication token is required.');

        const response = await backendApiInstance.get(`/api/calls/${id}`, {
          headers: { Authorization: `Bearer ${token}` },
        });

        console.log('Call data:', response.data);
        setCall(response.data);
      } catch (error) {
        console.error('Error fetching call details:', error);
        toast({
          title: 'Failed to load call details',
          description: 'Please try again later',
          variant: 'destructive',
        });
      } finally {
        setIsLoading(false);
      }
    };

    fetchCallDetails();
  }, [id, getToken, toast]);

  const handleDownloadReport = async () => {
    try {
      const token = await getToken({ template: 'base', leewayInSeconds: 300 });
      if (!token) throw new Error('Authentication token is required.');

      const response = await backendApiInstance.post(
        '/api/calls/download',
        { report_id: id },
        {
          headers: { Authorization: `Bearer ${token}` },
          responseType: 'blob',
        }
      );

      const blob = new Blob([response.data], {
        type: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
      });
      const url = window.URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = url;
      link.download = `call-analysis-${id}.xlsx`;
      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);
      window.URL.revokeObjectURL(url);

      toast({
        title: 'Download Started',
        description: 'Check your downloads folder',
      });
    } catch (error) {
      toast({
        title: 'Download Failed',
        description: 'Unable to download report',
        variant: 'destructive',
      });
    }
  };

  if (isLoading) {
    return (
      <div className='w-full flex justify-center items-center py-12'>
        <Loader2 className='h-8 w-8 animate-spin text-muted-foreground' />
      </div>
    );
  }

  if (!call) {
    return (
      <div className='w-full text-center py-12'>
        <AlertCircle className='h-8 w-8 mx-auto mb-4 text-red-500' />
        <p className='text-muted-foreground'>Call not found</p>
      </div>
    );
  }

  // Format lists to handle both array and string types
  const formatList = (data: any): string[] => {
    if (!data) return [];
    if (Array.isArray(data)) return data;
    if (typeof data === 'string') return [data];
    return [];
  };

  // Extract client profile data safely
  const clientProfile = call.analysis.client_profile || {};
  const keyPoints = formatList(call.analysis.key_points);
  const actionItems = formatList(call.analysis.action_items);
  const languageQuality = call.analysis.language_quality || {};

  return (
    <div className='w-full max-w-5xl mx-auto'>
      <Button
        variant='ghost'
        onClick={onBack}
        className='mb-4'
      >
        <ArrowLeft className='h-4 w-4 mr-2' />
        Back to list
      </Button>

      <div className='space-y-6'>
        <Card>
          <CardHeader>
            <div className='flex justify-between items-start'>
              <div>
                <CardTitle className='text-2xl'>{call.filename}</CardTitle>
                <CardDescription>Call Analysis Details</CardDescription>
              </div>
              <Badge
                variant='secondary'
                className={`${statusConfig[call.status]?.color || 'bg-gray-500'} text-white`}
              >
                {statusConfig[call.status]?.label || call.status}
              </Badge>
            </div>
          </CardHeader>

          <CardContent className='space-y-6'>
            <div className='grid grid-cols-2 gap-4'>
              <div className='flex items-center gap-2'>
                <Calendar className='h-4 w-4 text-muted-foreground' />
                <span className='text-sm text-muted-foreground'>
                  {formatDate(call.created_at)}
                </span>
              </div>
            </div>

            <div className='space-y-2'>
              <div className='flex items-center justify-between'>
                <div className='flex items-center gap-2'>
                  <BarChart3 className='h-4 w-4 text-muted-foreground' />
                  <span className='text-sm font-medium'>Total Score</span>
                </div>
                <span className='text-xl font-bold'>
                  {call.scores.total}/{call.scores.max_possible}
                </span>
              </div>
              <Progress
                value={(call.scores.total / call.scores.max_possible) * 100}
                className='h-2'
              />
            </div>
          </CardContent>
        </Card>

        <Tabs defaultValue='scores'>
          <TabsList className='grid w-full grid-cols-4'>
            <TabsTrigger value='scores'>
              <BarChart3 className='h-4 w-4 mr-2' />
              <span>Scores</span>
            </TabsTrigger>
            <TabsTrigger value='summary'>
              <FileText className='h-4 w-4 mr-2' />
              <span>Summary</span>
            </TabsTrigger>
            <TabsTrigger value='client'>
              <User className='h-4 w-4 mr-2' />
              <span>Client Profile</span>
            </TabsTrigger>
            <TabsTrigger value='transcript'>
              <MessageSquare className='h-4 w-4 mr-2' />
              <span>Transcript</span>
            </TabsTrigger>
          </TabsList>

          <TabsContent
            value='scores'
            className='mt-4 space-y-4'
          >
            <Card>
              <CardHeader>
                <CardTitle className='text-lg flex items-center'>
                  <BarChart3 className='h-5 w-5 mr-2' />
                  Detailed Scoring Analysis
                </CardTitle>
                <CardDescription>
                  Breakdown of each aspect of the sales call with detailed
                  feedback
                </CardDescription>
              </CardHeader>
              <CardContent>
                <div className='grid grid-cols-1 md:grid-cols-2 gap-4'>
                  {Object.entries(call.scores.details).map(([key, value]) => (
                    <ScoreTooltip
                      key={key}
                      category={key}
                      score={value}
                      analysisData={call.detailed_analysis[key]}
                    />
                  ))}
                </div>
              </CardContent>
            </Card>
          </TabsContent>

          <TabsContent
            value='summary'
            className='mt-4 space-y-4'
          >
            {/* Call Summary */}
            <Card>
              <CardHeader>
                <CardTitle className='text-lg flex items-center'>
                  <FileText className='h-5 w-5 mr-2' />
                  Call Summary
                </CardTitle>
              </CardHeader>
              <CardContent>
                <p className='text-sm text-muted-foreground'>
                  {call.analysis.call_summary || 'No summary available'}
                </p>
              </CardContent>
            </Card>

            {/* Key Points */}
            <Card>
              <CardHeader>
                <CardTitle className='text-lg flex items-center'>
                  <ListChecks className='h-5 w-5 mr-2' />
                  Key Points
                </CardTitle>
              </CardHeader>
              <CardContent>
                {keyPoints.length > 0 ? (
                  <ul className='list-disc pl-5 space-y-1 text-sm'>
                    {keyPoints.map((point, i) => (
                      <li
                        key={i}
                        className='text-muted-foreground'
                      >
                        {point}
                      </li>
                    ))}
                  </ul>
                ) : (
                  <p className='text-sm text-muted-foreground'>
                    No key points available
                  </p>
                )}
              </CardContent>
            </Card>

            {/* Action Items */}
            <Card>
              <CardHeader>
                <CardTitle className='text-lg flex items-center'>
                  <Target className='h-5 w-5 mr-2' />
                  Action Items
                </CardTitle>
              </CardHeader>
              <CardContent>
                {actionItems.length > 0 ? (
                  <ul className='list-disc pl-5 space-y-1 text-sm'>
                    {actionItems.map((item, i) => (
                      <li
                        key={i}
                        className='text-muted-foreground'
                      >
                        {item}
                      </li>
                    ))}
                  </ul>
                ) : (
                  <p className='text-sm text-muted-foreground'>
                    No action items available
                  </p>
                )}
              </CardContent>
            </Card>
          </TabsContent>

          <TabsContent
            value='client'
            className='mt-4 space-y-4'
          >
            <Card>
              <CardHeader>
                <CardTitle className='text-lg flex items-center'>
                  <User className='h-5 w-5 mr-2' />
                  Client Profile
                </CardTitle>
              </CardHeader>
              <CardContent className='space-y-4'>
                {clientProfile ? (
                  <>
                    <div>
                      <h3 className='text-sm font-semibold mb-1'>
                        Demographics
                      </h3>
                      <p className='text-sm text-muted-foreground'>
                        {clientProfile.demographics || 'Not available'}
                      </p>
                    </div>

                    <div>
                      <h3 className='text-sm font-semibold mb-1'>Needs</h3>
                      {formatList(clientProfile.needs).length > 0 ? (
                        <ul className='list-disc pl-5 space-y-1 text-sm'>
                          {formatList(clientProfile.needs).map((need, i) => (
                            <li
                              key={i}
                              className='text-muted-foreground'
                            >
                              {need}
                            </li>
                          ))}
                        </ul>
                      ) : (
                        <p className='text-sm text-muted-foreground'>
                          No needs identified
                        </p>
                      )}
                    </div>

                    <div>
                      <h3 className='text-sm font-semibold mb-1'>
                        Pain Points
                      </h3>
                      {formatList(clientProfile.pain_points).length > 0 ? (
                        <ul className='list-disc pl-5 space-y-1 text-sm'>
                          {formatList(clientProfile.pain_points).map(
                            (point, i) => (
                              <li
                                key={i}
                                className='text-muted-foreground'
                              >
                                {point}
                              </li>
                            )
                          )}
                        </ul>
                      ) : (
                        <p className='text-sm text-muted-foreground'>
                          No pain points identified
                        </p>
                      )}
                    </div>

                    <div>
                      <h3 className='text-sm font-semibold mb-1'>
                        Motivations
                      </h3>
                      {formatList(clientProfile.motivations).length > 0 ? (
                        <ul className='list-disc pl-5 space-y-1 text-sm'>
                          {formatList(clientProfile.motivations).map(
                            (motivation, i) => (
                              <li
                                key={i}
                                className='text-muted-foreground'
                              >
                                {motivation}
                              </li>
                            )
                          )}
                        </ul>
                      ) : (
                        <p className='text-sm text-muted-foreground'>
                          No motivations identified
                        </p>
                      )}
                    </div>

                    <div>
                      <h3 className='text-sm font-semibold mb-1'>Objections</h3>
                      {formatList(clientProfile.objections).length > 0 ? (
                        <ul className='list-disc pl-5 space-y-1 text-sm'>
                          {formatList(clientProfile.objections).map(
                            (objection, i) => (
                              <li
                                key={i}
                                className='text-muted-foreground'
                              >
                                {objection}
                              </li>
                            )
                          )}
                        </ul>
                      ) : (
                        <p className='text-sm text-muted-foreground'>
                          No objections identified
                        </p>
                      )}
                    </div>
                  </>
                ) : (
                  <p className='text-sm text-muted-foreground'>
                    No client profile available
                  </p>
                )}
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle className='text-lg flex items-center'>
                  <Pen className='h-5 w-5 mr-2' />
                  Language Quality
                </CardTitle>
              </CardHeader>
              <CardContent className='space-y-4'>
                {languageQuality ? (
                  <>
                    <div>
                      <h3 className='text-sm font-semibold mb-1'>
                        Positive Phrases
                      </h3>
                      {formatList(languageQuality.positive_phrases).length >
                      0 ? (
                        <ul className='list-disc pl-5 space-y-1 text-sm'>
                          {formatList(languageQuality.positive_phrases).map(
                            (phrase, i) => (
                              <li
                                key={i}
                                className='text-muted-foreground'
                              >
                                {phrase}
                              </li>
                            )
                          )}
                        </ul>
                      ) : (
                        <p className='text-sm text-muted-foreground'>
                          No positive phrases identified
                        </p>
                      )}
                    </div>

                    <div>
                      <h3 className='text-sm font-semibold mb-1'>
                        Negative Phrases
                      </h3>
                      {formatList(languageQuality.negative_phrases).length >
                      0 ? (
                        <ul className='list-disc pl-5 space-y-1 text-sm'>
                          {formatList(languageQuality.negative_phrases).map(
                            (phrase, i) => (
                              <li
                                key={i}
                                className='text-muted-foreground'
                              >
                                {phrase}
                              </li>
                            )
                          )}
                        </ul>
                      ) : (
                        <p className='text-sm text-muted-foreground'>
                          No negative phrases identified
                        </p>
                      )}
                    </div>

                    <div>
                      <h3 className='text-sm font-semibold mb-1'>
                        Communication Strengths
                      </h3>
                      {formatList(languageQuality.communication_strengths)
                        .length > 0 ? (
                        <ul className='list-disc pl-5 space-y-1 text-sm'>
                          {formatList(
                            languageQuality.communication_strengths
                          ).map((strength, i) => (
                            <li
                              key={i}
                              className='text-muted-foreground'
                            >
                              {strength}
                            </li>
                          ))}
                        </ul>
                      ) : (
                        <p className='text-sm text-muted-foreground'>
                          No communication strengths identified
                        </p>
                      )}
                    </div>

                    <div>
                      <h3 className='text-sm font-semibold mb-1'>
                        Communication Improvements
                      </h3>
                      {formatList(languageQuality.communication_improvements)
                        .length > 0 ? (
                        <ul className='list-disc pl-5 space-y-1 text-sm'>
                          {formatList(
                            languageQuality.communication_improvements
                          ).map((improvement, i) => (
                            <li
                              key={i}
                              className='text-muted-foreground'
                            >
                              {improvement}
                            </li>
                          ))}
                        </ul>
                      ) : (
                        <p className='text-sm text-muted-foreground'>
                          No communication improvements identified
                        </p>
                      )}
                    </div>
                  </>
                ) : (
                  <p className='text-sm text-muted-foreground'>
                    No language quality analysis available
                  </p>
                )}
              </CardContent>
            </Card>
          </TabsContent>

          <TabsContent
            value='transcript'
            className='mt-4'
          >
            <Card>
              <CardHeader>
                <CardTitle className='text-lg flex items-center'>
                  <MessageSquare className='h-5 w-5 mr-2' />
                  Call Transcript
                </CardTitle>
              </CardHeader>
              <CardContent>
                <div className='bg-muted p-4 rounded-md max-h-[500px] overflow-y-auto whitespace-pre-wrap'>
                  {call.analysis.transcript ? (
                    <p className='text-sm text-muted-foreground'>
                      {call.analysis.transcript}
                    </p>
                  ) : (
                    <p className='text-sm text-muted-foreground'>
                      No transcript available
                    </p>
                  )}
                </div>
              </CardContent>
            </Card>
          </TabsContent>
        </Tabs>

        {call.status === 'Report ready for download' && (
          <div className='flex justify-end'>
            <Button
              onClick={handleDownloadReport}
              className='gap-2'
            >
              <Download className='h-4 w-4' />
              Download Report
            </Button>
          </div>
        )}
      </div>
    </div>
  );
};

export default CallDetails;
