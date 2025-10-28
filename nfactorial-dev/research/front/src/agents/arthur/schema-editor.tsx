import React, { useEffect, useState, useRef, ChangeEvent } from 'react';
import { Trash2, Plus, Save, ArrowDown, ArrowUp } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';
import { Card, CardContent } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Textarea } from '@/components/ui/textarea';
import { toast } from '@/hooks/use-toast';
import { submitSchema } from '@/services/schema';
import { useAuth } from '@clerk/nextjs';
import { createChat } from '@/services/workspace';
import { useRouter } from 'next/navigation';
import { Alert, AlertDescription } from '@/components/ui/alert';

type FieldType = 'string' | 'number' | 'boolean';

interface SchemaField {
  name: string;
  description: string;
  type: FieldType;
  example: string | number | boolean;
}

interface SchemaEditorProps {
  initialSchema: SchemaField[];
  agentId: string;
  chatId: string | null;
}

interface AutoResizingTextareaProps {
  value: string;
  onChange: (e: ChangeEvent<HTMLTextAreaElement>) => void;
  placeholder?: string;
}

interface TypeOption {
  id: FieldType;
  label: string;
  icon: string;
  description: string;
}

const AutoResizingTextarea: React.FC<AutoResizingTextareaProps> = ({
  value,
  onChange,
  placeholder,
}) => {
  const textareaRef = useRef<HTMLTextAreaElement>(null);

  useEffect(() => {
    if (textareaRef.current) {
      textareaRef.current.style.height = 'auto';
      textareaRef.current.style.height = `${textareaRef.current.scrollHeight}px`;
    }
  }, [value]);

  return (
    <Textarea
      ref={textareaRef}
      value={value}
      onChange={onChange}
      placeholder={placeholder}
      className='min-h-[38px] resize-none overflow-hidden border-0 focus-visible:ring-1 bg-transparent hover:bg-muted/50 transition-colors'
      rows={1}
    />
  );
};

const availableTypes: TypeOption[] = [
  { id: 'string', label: 'Text', icon: 'Aa', description: 'For text values' },
  {
    id: 'number',
    label: 'Number',
    icon: '123',
    description: 'For numeric values',
  },
  {
    id: 'boolean',
    label: 'Boolean',
    icon: '0|1',
    description: 'For yes/no values',
  },
];

const SchemaEditor: React.FC<SchemaEditorProps> = ({
  initialSchema,
  agentId,
  chatId,
}) => {
  const [schema, setSchema] = useState<SchemaField[]>(initialSchema);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const { getToken } = useAuth();
  const router = useRouter();

  const handleAdd = () => {
    setSchema([
      ...schema,
      {
        name: '',
        description: '',
        type: 'string',
        example: '',
      },
    ]);
  };

  const handleSubmit = async () => {
    setIsSubmitting(true);
    try {
      const token = await getToken({ template: 'base', leewayInSeconds: 300 });
      if (!token) return;

      let localChatId = chatId;
      let shouldRedirect = false;
      if (!localChatId) {
        localChatId = await createChat(token, agentId);
        shouldRedirect = true;
      }
      if (localChatId) {
        const response = await submitSchema(token, localChatId, schema);
        if (response.status === 'ok') {
          console.log('final schema', schema);
          toast({
            title: '✨ Schema Saved',
            description: 'Your data schema has been saved successfully.',
          });
          if (shouldRedirect) {
            router.replace(`/agent/${agentId}/chat/${localChatId}`);
          } else {
            window.location.reload();
          }
        }
      }
    } catch (error) {
      toast({
        title: 'Error Saving Schema',
        description:
          error instanceof Error ? error.message : 'Unknown error occurred',
        variant: 'destructive',
      });
    } finally {
      setIsSubmitting(false);
    }
  };

  const handleFieldUpdate = (
    index: number,
    field: keyof SchemaField,
    value: string | boolean
  ) => {
    const newSchema = [...schema];
    newSchema[index] = { ...newSchema[index], [field]: value };
    setSchema(newSchema);
  };

  const handleMoveField = (index: number, direction: -1 | 1) => {
    const newSchema = [...schema];
    [newSchema[index], newSchema[index + direction]] = [
      newSchema[index + direction],
      newSchema[index],
    ];
    setSchema(newSchema);
  };

  const handleRemoveField = (index: number) => {
    setSchema(schema.filter((_, i) => i !== index));
  };

  return (
    <Card className='w-full max-w-6xl mx-auto shadow-lg border-none'>
      {/* <CardHeader className='space-y-3 bg-gradient-to-r from-blue-50 to-indigo-50 dark:from-gray-900 dark:to-gray-800 px-4 py-3'>
        <div className='flex items-center justify-between'>
          <div>
            <CardTitle className='text-xl font-semibold'>
              Data Schema Builder
            </CardTitle>
            <CardDescription className='mt-1 text-sm'>
              Create a structured format for your AI-processed data
            </CardDescription>
          </div>
          <div className='flex gap-2'>
            {availableTypes.map((type) => (
              <Badge
                key={type.id}
                variant='secondary'
                className='px-2 py-1 text-xs font-medium'
              >
                <span className='font-mono mr-1'>{type.icon}</span>
                {type.label}
              </Badge>
            ))}
          </div>
        </div>
      </CardHeader> */}

      <CardContent className='space-y-3 px-3 py-3'>
        {schema.length === 0 ? (
          <Alert>
            <AlertDescription>
              Start by adding columns to define your data structure
            </AlertDescription>
          </Alert>
        ) : (
          <div className='bg-card border shadow-sm'>
            <div className='max-h-[600px] overflow-y-auto'>
              <table className='w-full'>
                <thead className='bg-background sticky top-0 z-10'>
                  <tr>
                    <th className='px-6 py-4 text-left font-medium'>Column</th>
                    <th className='px-6 py-4 text-left font-medium'>
                      Description
                    </th>
                    <th className='px-6 py-4 text-left font-medium w-40'>
                      Type
                    </th>
                    <th className='px-6 py-4 text-left font-medium'>Example</th>
                    <th className='px-6 py-4 w-24'></th>
                  </tr>
                </thead>
                <tbody className='divide-y'>
                  {schema.map((field, index) => (
                    <tr
                      key={index}
                      className='group hover:bg-muted/50 transition-colors'
                    >
                      <td className='p-3'>
                        <Input
                          value={field.name || ''}
                          onChange={(e) =>
                            handleFieldUpdate(index, 'name', e.target.value)
                          }
                          placeholder='e.g. fullName'
                          className='font-mono'
                        />
                      </td>
                      <td className='p-3'>
                        <AutoResizingTextarea
                          value={field.description}
                          onChange={(e) =>
                            handleFieldUpdate(
                              index,
                              'description',
                              e.target.value
                            )
                          }
                          placeholder='Describe this column...'
                        />
                      </td>
                      <td className='p-3'>
                        <Select
                          value={field.type || 'string'} // Default to 'string'
                          onValueChange={(value) =>
                            handleFieldUpdate(index, 'type', value as FieldType)
                          }
                        >
                          <SelectTrigger>
                            <SelectValue />
                          </SelectTrigger>
                          <SelectContent>
                            {availableTypes.map((type) => (
                              <SelectItem
                                key={type.id}
                                value={type.id}
                              >
                                <div className='flex items-center gap-2'>
                                  <span className='font-mono'>{type.icon}</span>
                                  {type.label}
                                </div>
                              </SelectItem>
                            ))}
                          </SelectContent>
                        </Select>
                      </td>
                      <td className='p-3'>
                        {typeof field.example === 'boolean' ? (
                          <Button
                            variant={field.example ? 'default' : 'outline'}
                            onClick={() =>
                              handleFieldUpdate(
                                index,
                                'example',
                                !field.example
                              )
                            }
                          >
                            {field.example ? 'True' : 'False'}
                          </Button>
                        ) : (
                          <Input
                            value={field.example as string}
                            onChange={(e) =>
                              handleFieldUpdate(
                                index,
                                'example',
                                e.target.value
                              )
                            }
                            placeholder={`e.g. ${
                              field.type === 'string'
                                ? 'John Smith'
                                : field.type === 'number'
                                  ? '42'
                                  : 'true'
                            }`}
                          />
                        )}
                      </td>
                      <td className='p-3'>
                        <div className='flex justify-end gap-1 opacity-0 group-hover:opacity-100 transition-opacity'>
                          <Button
                            variant='ghost'
                            size='icon'
                            onClick={() => handleMoveField(index, -1)}
                            disabled={index === 0}
                          >
                            <ArrowUp className='w-4 h-4' />
                          </Button>
                          <Button
                            variant='ghost'
                            size='icon'
                            onClick={() => handleMoveField(index, 1)}
                            disabled={index === schema.length - 1}
                          >
                            <ArrowDown className='w-4 h-4' />
                          </Button>
                          <Button
                            variant='ghost'
                            size='icon'
                            onClick={() => handleRemoveField(index)}
                          >
                            <Trash2 className='w-4 h-4 text-destructive' />
                          </Button>
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}

        <div className='flex justify-between items-center pt-4'>
          <div className='space-x-3'>
            <Badge variant='secondary'>Columns: {schema.length}</Badge>
            {/* <Badge variant='secondary'>
              Column Types: {new Set(schema.map((f) => f.type)).size}
            </Badge> */}
          </div>
          <div className='flex gap-3'>
            <Button
              variant='outline'
              onClick={handleAdd}
              className='gap-2'
            >
              <Plus className='w-4 h-4' />
              Add Column
            </Button>
            <Button
              onClick={handleSubmit}
              disabled={isSubmitting || schema.length === 0}
              className='gap-2'
            >
              <Save className='w-4 h-4' />
              {isSubmitting ? 'Saving...' : 'Confirm'}
            </Button>
          </div>
        </div>
      </CardContent>
    </Card>
  );
};

export default SchemaEditor;
