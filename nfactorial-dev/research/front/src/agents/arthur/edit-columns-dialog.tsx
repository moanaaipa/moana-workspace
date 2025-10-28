'use client';

import * as React from 'react';
import { Dialog, DialogContent, DialogTrigger } from '@/components/ui/dialog';
import { Button } from '@/components/ui/button';
import SchemaEditor from '@/agents/arthur/schema-editor';

interface EditColumnsDialogProps {
  agentId: string;
  chatId: string;
  agentSchema: any;
}

const EditColumnsDialog: React.FC<EditColumnsDialogProps> = ({
  agentId,
  chatId,
  agentSchema,
}) => {
  const [open, setOpen] = React.useState(false);

  return (
    <Dialog
      open={open}
      onOpenChange={setOpen}
    >
      <DialogTrigger asChild>
        <Button
          variant='outline'
          className='w-full'
        >
          Edit columns
        </Button>
      </DialogTrigger>
      <DialogContent className='sm:max-w-[1100px]'>
        <SchemaEditor
          agentId={agentId}
          initialSchema={agentSchema}
          chatId={chatId}
        />
      </DialogContent>
    </Dialog>
  );
};

export default EditColumnsDialog;
