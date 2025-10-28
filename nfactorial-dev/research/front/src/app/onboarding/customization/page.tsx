'use client';

import { useState, useEffect } from 'react';
import { useRouter } from 'next/navigation';
import { zodResolver } from '@hookform/resolvers/zod';
import { useForm } from 'react-hook-form';
import * as z from 'zod';

import { Button } from '@/components/ui/button';
import {
  Card,
  CardContent,
  CardDescription,
  CardFooter,
  CardHeader,
  CardTitle,
} from '@/components/ui/card';
import {
  Form,
  FormControl,
  FormDescription,
  FormField,
  FormItem,
  FormLabel,
  FormMessage,
} from '@/components/ui/form';
import { Input } from '@/components/ui/input';
import { Textarea } from '@/components/ui/textarea';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';
import { Switch } from '@/components/ui/switch';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { Stepper, Step } from '@/components/ui/stepper';
import { Checkbox } from '@/components/ui/checkbox';
import { Separator } from '@/components/ui/separator';
import {
  Settings,
  PieChart,
  BarChart,
  LineChart,
  Table as TableIcon,
  MessageSquare,
  Bell,
  Share2,
  RefreshCw,
  Zap,
  CheckCircle,
  Loader2,
} from 'lucide-react';
import { Alert, AlertDescription, AlertTitle } from '@/components/ui/alert';
import { Badge } from '@/components/ui/badge';

// Define the form schema
const customizationFormSchema = z.object({
  projectName: z.string().min(1, 'Project name is required'),
  description: z.string().optional(),
  featuresEnabled: z.object({
    textToSql: z.boolean().default(true),
    visualizations: z.boolean().default(true),
    insights: z.boolean().default(true),
    dataAlerts: z.boolean().default(false),
    sharing: z.boolean().default(false),
    scheduling: z.boolean().default(false),
  }),
  visualizationTypes: z.object({
    barChart: z.boolean().default(true),
    lineChart: z.boolean().default(true),
    pieChart: z.boolean().default(true),
    scatterPlot: z.boolean().default(false),
    table: z.boolean().default(true),
    heatmap: z.boolean().default(false),
  }),
  defaultResults: z.number().min(10).max(1000).default(100),
});

type CustomizationFormValues = z.infer<typeof customizationFormSchema>;

export default function CustomizationPage() {
  const router = useRouter();
  const [activeStep, setActiveStep] = useState(2);
  const [selectedTables, setSelectedTables] = useState<string[]>([]);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [submitSuccess, setSubmitSuccess] = useState(false);

  useEffect(() => {
    // Check if we have connection details
    const connectionDetails = localStorage.getItem('dbConnection');
    const tableSelections = localStorage.getItem('selectedTables');

    if (!connectionDetails) {
      router.push('/onboarding');
      return;
    }

    if (!tableSelections) {
      router.push('/onboarding/schema-analysis');
      return;
    }

    try {
      setSelectedTables(JSON.parse(tableSelections));
    } catch (error) {
      console.error('Error parsing selected tables:', error);
    }
  }, [router]);

  // Default form values
  const defaultValues: Partial<CustomizationFormValues> = {
    projectName: 'My Data Analyst Project',
    description: 'AI-powered analysis of my database',
    featuresEnabled: {
      textToSql: true,
      visualizations: true,
      insights: true,
      dataAlerts: true,
      sharing: true,
      scheduling: true,
    },
    visualizationTypes: {
      barChart: true,
      lineChart: true,
      pieChart: true,
      scatterPlot: true,
      table: true,
      heatmap: true,
    },
    defaultResults: 100,
  };

  const form = useForm<CustomizationFormValues>({
    resolver: zodResolver(customizationFormSchema),
    defaultValues,
    mode: 'onChange',
  });

  async function onSubmit(values: CustomizationFormValues) {
    setIsSubmitting(true);

    try {
      // In a real application, you would save these settings to your backend
      // For now, we'll just simulate a delay and success
      await new Promise((resolve) => setTimeout(resolve, 1000));

      // Store settings in localStorage
      localStorage.setItem('analyzerSettings', JSON.stringify(values));

      // Show success message
      setSubmitSuccess(true);

      // Wait a moment before redirecting
      setTimeout(() => {
        router.push('/analytics');
      }, 1500);
    } catch (error) {
      console.error('Error saving settings:', error);
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <div className='container max-w-4xl py-10 mx-auto'>
      <Stepper
        activeStep={activeStep}
        className='mb-8'
      >
        <Step title='Database Connection' />
        <Step title='Schema Analysis' />
        <Step title='Customization' />
        <Step title='Done' />
      </Stepper>

      <Card className='w-full border-border bg-card'>
        <CardHeader>
          <CardTitle>Customize Your Data Analyst</CardTitle>
          <CardDescription>
            Configure how you want to interact with your data. You can always
            change these settings later.
          </CardDescription>
        </CardHeader>
        <CardContent>
          <Tabs
            defaultValue='general'
            className='w-full'
          >
            <TabsList className='grid grid-cols-3 mb-6'>
              <TabsTrigger
                value='general'
                className='data-[state=active]:bg-muted'
              >
                <Settings className='h-4 w-4 mr-2' />
                General
              </TabsTrigger>
              <TabsTrigger
                value='features'
                className='data-[state=active]:bg-muted'
              >
                <Zap className='h-4 w-4 mr-2' />
                Features
              </TabsTrigger>
              <TabsTrigger
                value='visualizations'
                className='data-[state=active]:bg-muted'
              >
                <PieChart className='h-4 w-4 mr-2' />
                Visualizations
              </TabsTrigger>
            </TabsList>

            <Form {...form}>
              <form
                onSubmit={form.handleSubmit(onSubmit)}
                className='space-y-6'
              >
                <TabsContent
                  value='general'
                  className='mt-0 space-y-6'
                >
                  <FormField
                    control={form.control}
                    name='projectName'
                    render={({ field }) => (
                      <FormItem>
                        <FormLabel>Project Name</FormLabel>
                        <FormControl>
                          <Input
                            placeholder='My Data Analysis Project'
                            className='bg-muted text-foreground border-border'
                            {...field}
                          />
                        </FormControl>
                        <FormDescription>
                          This will be used as the title for your data analyst
                          dashboard.
                        </FormDescription>
                        <FormMessage />
                      </FormItem>
                    )}
                  />

                  <FormField
                    control={form.control}
                    name='description'
                    render={({ field }) => (
                      <FormItem>
                        <FormLabel>Description</FormLabel>
                        <FormControl>
                          <Textarea
                            placeholder='Describe your project...'
                            className='min-h-24 bg-muted text-foreground border-border'
                            {...field}
                          />
                        </FormControl>
                        <FormDescription>
                          Optional description of what you&apos;re trying to
                          analyze.
                        </FormDescription>
                        <FormMessage />
                      </FormItem>
                    )}
                  />

                  <FormField
                    control={form.control}
                    name='defaultResults'
                    render={({ field }) => (
                      <FormItem>
                        <FormLabel>Default Results Limit</FormLabel>
                        <FormControl>
                          <Input
                            type='number'
                            min='10'
                            max='1000'
                            className='bg-muted text-foreground border-border'
                            {...field}
                            onChange={(e) =>
                              field.onChange(parseInt(e.target.value))
                            }
                          />
                        </FormControl>
                        <FormDescription>
                          The default number of rows to return in query results
                          (10-1000).
                        </FormDescription>
                        <FormMessage />
                      </FormItem>
                    )}
                  />

                  <div className='rounded-md border border-border p-4 bg-muted/5'>
                    <h3 className='text-md font-medium mb-2'>
                      Selected Tables
                    </h3>
                    <div className='flex flex-wrap gap-2'>
                      {selectedTables.map((tableName) => (
                        <Badge
                          key={tableName}
                          className='bg-primary/20 text-primary-foreground'
                        >
                          {tableName}
                        </Badge>
                      ))}
                    </div>
                    <p className='mt-3 text-sm text-muted-foreground'>
                      These are the tables you selected in the previous step.
                      They will be available for querying and analysis.
                    </p>
                  </div>
                </TabsContent>

                <TabsContent
                  value='features'
                  className='mt-0 space-y-6'
                >
                  <div className='space-y-4'>
                    <h3 className='text-lg font-medium'>
                      Enable/Disable Features
                    </h3>
                    <p className='text-sm text-muted-foreground'>
                      Control which features are available in your data analyst
                      dashboard.
                    </p>

                    <Separator className='my-4 bg-border' />

                    <FormField
                      control={form.control}
                      name='featuresEnabled.textToSql'
                      render={({ field }) => (
                        <FormItem className='flex flex-row items-center justify-between rounded-md border border-border p-4'>
                          <div className='space-y-0.5'>
                            <FormLabel className='flex items-center'>
                              <MessageSquare className='h-5 w-5 mr-2 text-primary' />
                              Natural Language to SQL
                            </FormLabel>
                            <FormDescription>
                              Ask questions in plain English and get SQL
                              queries.
                            </FormDescription>
                          </div>
                          <FormControl>
                            <Switch
                              checked={field.value}
                              onCheckedChange={field.onChange}
                              className='data-[state=checked]:bg-primary'
                            />
                          </FormControl>
                        </FormItem>
                      )}
                    />

                    <FormField
                      control={form.control}
                      name='featuresEnabled.visualizations'
                      render={({ field }) => (
                        <FormItem className='flex flex-row items-center justify-between rounded-md border border-border p-4'>
                          <div className='space-y-0.5'>
                            <FormLabel className='flex items-center'>
                              <PieChart className='h-5 w-5 mr-2 text-primary' />
                              Data Visualizations
                            </FormLabel>
                            <FormDescription>
                              Generate charts and graphs from your query
                              results.
                            </FormDescription>
                          </div>
                          <FormControl>
                            <Switch
                              checked={field.value}
                              onCheckedChange={field.onChange}
                              className='data-[state=checked]:bg-primary'
                            />
                          </FormControl>
                        </FormItem>
                      )}
                    />

                    <FormField
                      control={form.control}
                      name='featuresEnabled.insights'
                      render={({ field }) => (
                        <FormItem className='flex flex-row items-center justify-between rounded-md border border-border p-4'>
                          <div className='space-y-0.5'>
                            <FormLabel className='flex items-center'>
                              <Zap className='h-5 w-5 mr-2 text-primary' />
                              AI Insights
                            </FormLabel>
                            <FormDescription>
                              Get AI-powered insights and explanations about
                              your data.
                            </FormDescription>
                          </div>
                          <FormControl>
                            <Switch
                              checked={field.value}
                              onCheckedChange={field.onChange}
                              className='data-[state=checked]:bg-primary'
                            />
                          </FormControl>
                        </FormItem>
                      )}
                    />

                    <FormField
                      control={form.control}
                      name='featuresEnabled.dataAlerts'
                      render={({ field }) => (
                        <FormItem className='flex flex-row items-center justify-between rounded-md border border-border p-4'>
                          <div className='space-y-0.5'>
                            <FormLabel className='flex items-center'>
                              <Bell className='h-5 w-5 mr-2 text-primary' />
                              Data Alerts
                            </FormLabel>
                            <FormDescription>
                              Set up alerts for when your data meets certain
                              conditions.
                            </FormDescription>
                          </div>
                          <FormControl>
                            <Switch
                              checked={field.value}
                              onCheckedChange={field.onChange}
                              className='data-[state=checked]:bg-primary'
                            />
                          </FormControl>
                        </FormItem>
                      )}
                    />

                    <FormField
                      control={form.control}
                      name='featuresEnabled.sharing'
                      render={({ field }) => (
                        <FormItem className='flex flex-row items-center justify-between rounded-md border border-border p-4'>
                          <div className='space-y-0.5'>
                            <FormLabel className='flex items-center'>
                              <Share2 className='h-5 w-5 mr-2 text-primary' />
                              Sharing & Export
                            </FormLabel>
                            <FormDescription>
                              Share your queries and visualizations with others.
                            </FormDescription>
                          </div>
                          <FormControl>
                            <Switch
                              checked={field.value}
                              onCheckedChange={field.onChange}
                              className='data-[state=checked]:bg-primary'
                            />
                          </FormControl>
                        </FormItem>
                      )}
                    />

                    <FormField
                      control={form.control}
                      name='featuresEnabled.scheduling'
                      render={({ field }) => (
                        <FormItem className='flex flex-row items-center justify-between rounded-md border border-border p-4'>
                          <div className='space-y-0.5'>
                            <FormLabel className='flex items-center'>
                              <RefreshCw className='h-5 w-5 mr-2 text-primary' />
                              Scheduled Analysis
                            </FormLabel>
                            <FormDescription>
                              Schedule regular queries and reports.
                            </FormDescription>
                          </div>
                          <FormControl>
                            <Switch
                              checked={field.value}
                              onCheckedChange={field.onChange}
                              className='data-[state=checked]:bg-primary'
                            />
                          </FormControl>
                        </FormItem>
                      )}
                    />
                  </div>
                </TabsContent>

                <TabsContent
                  value='visualizations'
                  className='mt-0 space-y-6'
                >
                  <div className='space-y-4'>
                    <h3 className='text-lg font-medium'>Visualization Types</h3>
                    <p className='text-sm text-muted-foreground'>
                      Select which visualization types you want to enable.
                    </p>

                    <Separator className='my-4 bg-border' />

                    <div className='grid grid-cols-1 md:grid-cols-2 gap-4'>
                      <FormField
                        control={form.control}
                        name='visualizationTypes.barChart'
                        render={({ field }) => (
                          <FormItem className='flex items-start space-x-3 space-y-0 rounded-md border border-border p-4'>
                            <FormControl>
                              <Checkbox
                                checked={field.value}
                                onCheckedChange={field.onChange}
                                className='data-[state=checked]:bg-primary data-[state=checked]:border-primary mt-1'
                              />
                            </FormControl>
                            <div className='space-y-1 leading-none'>
                              <FormLabel className='flex items-center'>
                                <BarChart className='h-5 w-5 mr-2 text-primary' />
                                Bar Charts
                              </FormLabel>
                              <FormDescription>
                                Compare values across categories.
                              </FormDescription>
                            </div>
                          </FormItem>
                        )}
                      />

                      <FormField
                        control={form.control}
                        name='visualizationTypes.lineChart'
                        render={({ field }) => (
                          <FormItem className='flex items-start space-x-3 space-y-0 rounded-md border border-border p-4'>
                            <FormControl>
                              <Checkbox
                                checked={field.value}
                                onCheckedChange={field.onChange}
                                className='data-[state=checked]:bg-primary data-[state=checked]:border-primary mt-1'
                              />
                            </FormControl>
                            <div className='space-y-1 leading-none'>
                              <FormLabel className='flex items-center'>
                                <LineChart className='h-5 w-5 mr-2 text-primary' />
                                Line Charts
                              </FormLabel>
                              <FormDescription>
                                Visualize trends over time.
                              </FormDescription>
                            </div>
                          </FormItem>
                        )}
                      />

                      <FormField
                        control={form.control}
                        name='visualizationTypes.pieChart'
                        render={({ field }) => (
                          <FormItem className='flex items-start space-x-3 space-y-0 rounded-md border border-border p-4'>
                            <FormControl>
                              <Checkbox
                                checked={field.value}
                                onCheckedChange={field.onChange}
                                className='data-[state=checked]:bg-primary data-[state=checked]:border-primary mt-1'
                              />
                            </FormControl>
                            <div className='space-y-1 leading-none'>
                              <FormLabel className='flex items-center'>
                                <PieChart className='h-5 w-5 mr-2 text-primary' />
                                Pie Charts
                              </FormLabel>
                              <FormDescription>
                                Show composition or proportions.
                              </FormDescription>
                            </div>
                          </FormItem>
                        )}
                      />

                      <FormField
                        control={form.control}
                        name='visualizationTypes.scatterPlot'
                        render={({ field }) => (
                          <FormItem className='flex items-start space-x-3 space-y-0 rounded-md border border-border p-4'>
                            <FormControl>
                              <Checkbox
                                checked={field.value}
                                onCheckedChange={field.onChange}
                                className='data-[state=checked]:bg-primary data-[state=checked]:border-primary mt-1'
                              />
                            </FormControl>
                            <div className='space-y-1 leading-none'>
                              <FormLabel className='flex items-center'>
                                <div className='h-5 w-5 mr-2 text-primary flex items-center justify-center'>
                                  ⟡
                                </div>
                                Scatter Plots
                              </FormLabel>
                              <FormDescription>
                                Identify correlations between variables.
                              </FormDescription>
                            </div>
                          </FormItem>
                        )}
                      />

                      <FormField
                        control={form.control}
                        name='visualizationTypes.table'
                        render={({ field }) => (
                          <FormItem className='flex items-start space-x-3 space-y-0 rounded-md border border-border p-4'>
                            <FormControl>
                              <Checkbox
                                checked={field.value}
                                onCheckedChange={field.onChange}
                                className='data-[state=checked]:bg-primary data-[state=checked]:border-primary mt-1'
                              />
                            </FormControl>
                            <div className='space-y-1 leading-none'>
                              <FormLabel className='flex items-center'>
                                <TableIcon className='h-5 w-5 mr-2 text-primary' />
                                Tables
                              </FormLabel>
                              <FormDescription>
                                Display detailed data in a tabular format.
                              </FormDescription>
                            </div>
                          </FormItem>
                        )}
                      />

                      <FormField
                        control={form.control}
                        name='visualizationTypes.heatmap'
                        render={({ field }) => (
                          <FormItem className='flex items-start space-x-3 space-y-0 rounded-md border border-border p-4'>
                            <FormControl>
                              <Checkbox
                                checked={field.value}
                                onCheckedChange={field.onChange}
                                className='data-[state=checked]:bg-primary data-[state=checked]:border-primary mt-1'
                              />
                            </FormControl>
                            <div className='space-y-1 leading-none'>
                              <FormLabel className='flex items-center'>
                                <div className='h-5 w-5 mr-2 text-primary flex items-center justify-center'>
                                  ▣
                                </div>
                                Heatmaps
                              </FormLabel>
                              <FormDescription>
                                Visualize intensity of values in a matrix.
                              </FormDescription>
                            </div>
                          </FormItem>
                        )}
                      />
                    </div>
                  </div>
                </TabsContent>

                {submitSuccess && (
                  <Alert className='bg-green-950 border-green-800 text-green-100 mt-6'>
                    <CheckCircle className='h-4 w-4 text-green-400' />
                    <AlertTitle className='text-green-100'>
                      Setup Complete
                    </AlertTitle>
                    <AlertDescription className='text-green-200'>
                      Your data analyst has been configured successfully.
                      Redirecting to dashboard...
                    </AlertDescription>
                  </Alert>
                )}

                <div className='flex justify-between border-t border-border pt-6'>
                  <Button
                    type='button'
                    variant='outline'
                    onClick={() => router.push('/onboarding/schema-analysis')}
                    className='border-border bg-transparent text-foreground hover:bg-muted/20'
                  >
                    Back
                  </Button>

                  <Button
                    type='submit'
                    disabled={isSubmitting}
                    className='bg-primary hover:bg-primary/90 text-primary-foreground'
                  >
                    {isSubmitting ? (
                      <>
                        <Loader2 className='mr-2 h-4 w-4 animate-spin' />
                        Saving...
                      </>
                    ) : (
                      'Finish Setup'
                    )}
                  </Button>
                </div>
              </form>
            </Form>
          </Tabs>
        </CardContent>
      </Card>
    </div>
  );
}
