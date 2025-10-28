export interface Price {
  id: string;
  stripe_price_id: string;
  amount: number;
  currency: string;
  interval: string;
  is_active: boolean;
  plan_id: string;
  created_at: string;
  updated_at: string;
}

export interface Plan {
  id: string;
  stripe_product_id: string;
  name: string;
  description: string;
  shallow_search_limit: number;
  deep_search_limit: number;
  deep_search_llm: string;
  features: string[];
  is_active: boolean;
  created_at: string;
  updated_at: string;
  prices: Price[]; // Array of prices
}

export interface CurrentSubscription {
  subscription_id: string | null;
  plan_id: string | null;
  status: string;
}

export interface SubscriptionPlansResponse {
  plans: Plan[];
  current_subscription: CurrentSubscription;
}
