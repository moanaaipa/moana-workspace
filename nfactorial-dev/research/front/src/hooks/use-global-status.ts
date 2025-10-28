import { useState, useEffect } from 'react';
import { toast } from '@/hooks/use-toast';

interface Status {
  color: string;
  content?: string;
}

const useGlobalStatus = (
  initialStatus: Status,
  setResponseLoading: (loading: boolean) => void
) => {
  const [globalStatus, setGlobalStatus] = useState(initialStatus);

  useEffect(() => {
    switch (globalStatus.color) {
      case 'yellow':
        setResponseLoading(true);
        break;
      case 'red':
        setResponseLoading(false);
        toast({ title: 'Error', description: globalStatus.content });
        break;
      default:
        setResponseLoading(false);
    }
  }, [globalStatus.color, setResponseLoading]);

  return { globalStatus, setGlobalStatus };
};

export default useGlobalStatus;
