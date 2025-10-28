import React, { useState } from 'react';
import 'katex/dist/katex.min.css';
import { InlineMath, BlockMath } from 'react-katex';
import {
  Card,
  CardContent,
  CardDescription,
  CardFooter,
  CardHeader,
  CardTitle,
} from '@/components/ui/card';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { Button } from '@/components/ui/button';
import { Textarea } from '@/components/ui/textarea';
import { Switch } from '@/components/ui/switch';
import { Label } from '@/components/ui/label';
import { AlertCircle } from 'lucide-react';
import { Alert, AlertDescription, AlertTitle } from '@/components/ui/alert';

// Define the props interface for the LaTeX component
interface LaTeXRendererProps {
  content?: string;
  defaultContent?: string;
  isEditable?: boolean;
  displayMode?: 'inline' | 'block' | 'both';
  className?: string;
}

const LaTeXRenderer: React.FC<LaTeXRendererProps> = ({
  content,
  defaultContent = '\\int_{-\\infty}^{\\infty} e^{-x^2} dx = \\sqrt{\\pi}',
  isEditable = true,
  displayMode = 'both',
  className = '',
}) => {
  const [equation, setEquation] = useState<string>(content || defaultContent);
  const [error, setError] = useState<string | null>(null);
  const [activeTab, setActiveTab] = useState<string>(
    displayMode === 'inline' ? 'inline' : 'block'
  );

  // Handle rendering errors
  const handleError = (err: Error) => {
    setError(err.message);
    return <span className='text-red-500'>Error rendering LaTeX</span>;
  };

  // Update equation when content prop changes
  React.useEffect(() => {
    if (content) {
      setEquation(content);
    }
  }, [content]);

  return (
    <Card className={`w-full ${className}`}>
      <CardHeader>
        <CardTitle>LaTeX Renderer</CardTitle>
        <CardDescription>
          Render beautiful mathematical equations with LaTeX
        </CardDescription>
      </CardHeader>
      <CardContent>
        {error && (
          <Alert
            variant='destructive'
            className='mb-4'
          >
            <AlertCircle className='h-4 w-4' />
            <AlertTitle>Error</AlertTitle>
            <AlertDescription>{error}</AlertDescription>
          </Alert>
        )}

        {displayMode === 'both' ? (
          <Tabs
            defaultValue={activeTab}
            onValueChange={setActiveTab}
            className='w-full'
          >
            <TabsList className='grid w-full grid-cols-2'>
              <TabsTrigger value='inline'>Inline Math</TabsTrigger>
              <TabsTrigger value='block'>Block Math</TabsTrigger>
            </TabsList>
            <TabsContent
              value='inline'
              className='pt-4'
            >
              <div className='p-4 bg-gray-50 rounded-md dark:bg-gray-800'>
                <p className='text-gray-700 dark:text-gray-300'>
                  Inline equation: <InlineMath math={equation} />
                </p>
              </div>
            </TabsContent>
            <TabsContent
              value='block'
              className='pt-4'
            >
              <div className='p-4 flex justify-center bg-gray-50 rounded-md dark:bg-gray-800'>
                <BlockMath math={equation} />
              </div>
            </TabsContent>
          </Tabs>
        ) : displayMode === 'inline' ? (
          <div className='p-4 bg-gray-50 rounded-md dark:bg-gray-800'>
            <p className='text-gray-700 dark:text-gray-300'>
              <InlineMath math={equation} />
            </p>
          </div>
        ) : (
          <div className='p-4 flex justify-center bg-gray-50 rounded-md dark:bg-gray-800'>
            <BlockMath math={equation} />
          </div>
        )}

        {isEditable && (
          <div className='mt-4'>
            <Label
              htmlFor='latex-input'
              className='mb-2 block'
            >
              LaTeX Code
            </Label>
            <Textarea
              id='latex-input'
              value={equation}
              onChange={(e) => {
                setEquation(e.target.value);
                setError(null);
              }}
              placeholder='Enter LaTeX code'
              className='font-mono'
              rows={3}
            />
          </div>
        )}
      </CardContent>
      {isEditable && (
        <CardFooter className='flex justify-between'>
          <div className='flex items-center space-x-2'>
            <Switch
              id='display-toggle'
              checked={
                displayMode === 'both'
                  ? activeTab === 'block'
                  : displayMode === 'block'
              }
              onCheckedChange={(checked) => {
                if (displayMode === 'both') {
                  setActiveTab(checked ? 'block' : 'inline');
                }
              }}
              disabled={displayMode !== 'both'}
            />
            <Label htmlFor='display-toggle'>
              {displayMode === 'both'
                ? activeTab === 'block'
                  ? 'Block Display'
                  : 'Inline Display'
                : displayMode === 'block'
                  ? 'Block Display'
                  : 'Inline Display'}
            </Label>
          </div>
          <Button
            variant='outline'
            onClick={() => setEquation(defaultContent)}
          >
            Reset
          </Button>
        </CardFooter>
      )}
    </Card>
  );
};

export default LaTeXRenderer;
