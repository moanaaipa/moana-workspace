// app/providers.js
'use client';
import posthog from 'posthog-js';
import { PostHogProvider } from 'posthog-js/react';
import { ReactNode } from 'react';

const IS_PROD = process.env.NODE_ENV === 'production';

if (typeof window !== 'undefined' && IS_PROD) {
  posthog.init(process.env.NEXT_PUBLIC_POSTHOG_KEY || '', {
    debug: !IS_PROD,
    api_host: process.env.NEXT_PUBLIC_POSTHOG_HOST || '',
    person_profiles: 'identified_only', // or 'always' to create profiles for anonymous users as well
  });
} else {
  // Completely disable PostHog in non-production environments
  posthog.opt_out_capturing();
}

export function CSPostHogProvider({ children }: { children: ReactNode }) {
  return IS_PROD ? (
    <PostHogProvider client={posthog}>{children}</PostHogProvider>
  ) : (
    <>{children}</>
  );
}
