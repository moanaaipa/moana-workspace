import { FC, useState } from 'react';
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
} from './ui/alert-dialog';
import { Button } from './ui/button';

interface DeleteSourcesButtonProps {
  setFiles: React.Dispatch<React.SetStateAction<File[]>>;
  setLinks: React.Dispatch<React.SetStateAction<string[]>>;
}

const DeleteSourcesButton: FC<DeleteSourcesButtonProps> = ({
  setFiles,
  setLinks,
}) => {
  const [isDeleteDialogOpen, setIsDeleteDialogOpen] = useState(false);
  return (
    <>
      <Button
        variant='destructive'
        className='text-[#FFC9C9] bg-[#E0313133] hover:bg-[#E0313150]'
        onClick={() => setIsDeleteDialogOpen(true)}
      >
        Delete all
      </Button>
      <AlertDialog
        open={isDeleteDialogOpen}
        onOpenChange={setIsDeleteDialogOpen}
      >
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>Delete sources</AlertDialogTitle>
            <AlertDialogDescription>
              Are you sure you want to delete all the sources?
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel>No, cancel</AlertDialogCancel>
            <AlertDialogAction
              onClick={() => {
                setFiles([]);
                setLinks([]);
                setIsDeleteDialogOpen(false);
              }}
              className='bg-destructive hover:bg-destructive/90'
            >
              Yes, delete
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </>
  );
};

export default DeleteSourcesButton;
