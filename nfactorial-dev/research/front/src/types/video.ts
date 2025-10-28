// types.ts
export interface Video {
  id: string;
  url: string;
  title: string;
  thumbnail_url: string;
  eta: string;
  nuggets: {
    id: string;
    text: string;
    reason: string;
    url: string;
    created_at: string;
    updated_at: string;
  }[];
  status: string;
  status_message?: string;
  created_at: string;
  updated_at: string;
}
