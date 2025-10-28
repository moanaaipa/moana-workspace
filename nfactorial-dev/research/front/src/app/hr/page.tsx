'use client';

import { useRouter } from 'next/navigation';
import LoadingSpinner from '@/components/loading-spinner';

const agentId =
  process.env.NEXT_PUBLIC_ENVIRONMENT === 'production'
    ? '16f2274c-43f3-4e64-b990-908fdde5de93'
    : 'cbbd834a-f748-4ca4-bc2e-21bb2163a5cb';

const HRPage = () => {
  const router = useRouter();
  router.replace(`/agent/${agentId}`);

  return (
    <div className='flex items-center justify-center min-h-screen'>
      <LoadingSpinner />
    </div>
  );
};

export default HRPage;
