// types/pricing.ts

import React from 'react';

export interface PricingFeature {
  title: string;
  included: boolean;
  tooltip?: string;
}

interface BasePlan {
  name: string;
  description?: string;
  features: PricingFeature[];
  priceId?: string;
  targetAudience?: string;
  icon?: React.ReactNode;
}

export interface SubscriptionPlan extends BasePlan {
  type: 'subscription';
  price: number | 'Free' | 'Custom';
  period?: string;
  quickSearches?: number | string;
  deepSearches?: number | string;
  poweredBy?: string;
  freeTrialDays?: number;
}

export interface OneTimePlan extends BasePlan {
  type: 'one-time';
  price: number;
}

export type PricingPlan = SubscriptionPlan | OneTimePlan;

// Helper function to create specialized agent plan
export function createSpecializedPlan(agent: any): PricingPlan {
  const baseProps = {
    name: agent.name,
    description: agent.description,
    icon: React.cloneElement(agent.icon as React.ReactElement, {
      className: 'h-5 w-5 text-primary',
    }),
    features: agent.features.map((feature: string) => ({
      title: feature,
      included: true,
    })),
    targetAudience: agent.targetAudience,
    priceId: agent.priceId,
  };

  if (agent.oneTimePayment) {
    return {
      ...baseProps,
      type: 'one-time',
      price: agent.oneTimePayment.price,
    };
  }

  return {
    ...baseProps,
    type: 'subscription',
    price: agent.subscription?.monthlyPrice || 0,
    period: '/month',
    freeTrialDays: agent.subscription?.freeTrialDays,
  };
}
