import backendApiInstance from '.';

export type AgentDetails = {
  agentType: string;
  limits: {
    shallowSearchLimit?: number;
    deepSearchLimit?: number;
    filesUploadLimit?: number;
    youtubeVideoLimit?: number;
    lectureVideoLimit?: number;
    inputFilesLimit?: number;
    inputFilesPagesLimit?: number;
    questionFilesLimit?: number;
    questionFilesPagesLimit?: number;
    chatMessagesLimit?: number;
    candidatesUploadLimit?: number;
    mediaUploadLimit?: number;
  };
  usage: {
    shallowSearchUsed?: number;
    deepSearchUsed?: number;
    filesUploaded?: number;
    videosCreated?: number;
    input_files_uploaded?: number;
    input_files_pages_uploaded?: number;
    question_files_uploaded?: number;
    question_files_pages_uploaded?: number;
    chatMessagesSent?: number;
    candidatesUploaded?: number;
    mediaUploaded?: number;
  };
};

export type SubscriptionStatus = {
  isPremium: boolean;
  agents: AgentDetails[];
};

export const getSubscriptionStatus = async (
  token: string
): Promise<SubscriptionStatus> => {
  const response = await backendApiInstance.get('/api/subscription/status/', {
    headers: { Authorization: `Bearer ${token}` },
  });

  const subscriptionStatus: SubscriptionStatus = {
    isPremium: response.data.is_premium,
    agents: response.data.agents.map((agent: any) => {
      const agentDetails: AgentDetails = {
        agentType: agent.agent_type,
        limits: {},
        usage: {},
      };

      if (agent.agent_type === 'q/a') {
        agentDetails.limits = {
          shallowSearchLimit: agent.limits.shallow_search_limit,
          deepSearchLimit: agent.limits.deep_search_limit,
        };
        agentDetails.usage = {
          shallowSearchUsed: agent.usage.shallow_search_used,
          deepSearchUsed: agent.usage.deep_search_used,
        };
      }
      if (agent.agent_type === 'table') {
        agentDetails.limits = {
          filesUploadLimit: agent.limits.files_upload_limit,
        };
        agentDetails.usage = {
          filesUploaded: agent.usage.files_uploaded,
        };
      }
      if (agent.agent_type === 'youtube') {
        agentDetails.limits = {
          youtubeVideoLimit: agent.limits.youtube_video_limit,
        };
        agentDetails.usage = {
          videosCreated: agent.usage.videos_created,
        };
      }

      if (agent.agent_type === 'lecture') {
        agentDetails.limits = {
          lectureVideoLimit: agent.limits.lecture_video_limit,
        };
        agentDetails.usage = {
          videosCreated: agent.usage.videos_created,
        };
      }
      if (agent.agent_type === 'librarian') {
        agentDetails.limits = {
          inputFilesPagesLimit: agent.limits.input_files_pages_limit,
          questionFilesPagesLimit: agent.limits.question_files_pages_limit,
        };
        agentDetails.usage = {
          input_files_pages_uploaded: agent.usage.input_files_pages_uploaded,
          question_files_pages_uploaded:
            agent.usage.question_files_pages_uploaded,
        };
      }
      if (agent.agent_type === 'hr') {
        agentDetails.limits = {
          chatMessagesLimit: agent.limits.chat_messages_limit,
        };
        agentDetails.usage = {
          chatMessagesSent: agent.usage.chat_messages_sent,
        };
      }

      if (agent.agent_type === 'oleg') {
        agentDetails.limits = {
          chatMessagesLimit: agent.limits.chat_messages_limit,
        };
        agentDetails.usage = {
          chatMessagesSent: agent.usage.chat_messages_sent,
        };
      }

      if (agent.agent_type === 'elvira') {
        agentDetails.limits = {
          chatMessagesLimit: agent.limits.chat_messages_limit,
        };
        agentDetails.usage = {
          chatMessagesSent: agent.usage.chat_messages_sent,
        };
      }

      if (agent.agent_type === 'recruiter') {
        agentDetails.limits = {
          candidatesUploadLimit: agent.limits.candidates_upload_limit,
        };
        agentDetails.usage = {
          candidatesUploaded: agent.usage.candidates_uploaded,
        };
      }

      if (agent.agent_type === 'calls') {
        agentDetails.limits = {
          mediaUploadLimit: agent.limits.media_upload_limit,
        };
        agentDetails.usage = {
          mediaUploaded: agent.usage.media_uploaded,
        };
      }

      return agentDetails;
    }),
  };

  return subscriptionStatus;
};

export const cancelSubscription = async (token: string) => {
  const response = await backendApiInstance.post(
    '/api/stripe/cancel-subscription',
    null,
    {
      headers: { Authorization: `Bearer ${token}` },
    }
  );

  return {
    shallowSearchesLeft: response.data.shallow_searches_left,
    deepSearchesLeft: response.data.deep_searches_left,
    expiresAt: response.data.expires,
  };
};
