import axios from 'axios';
import backendApiInstance from '.';
export interface QuickAction {
  name: string;
  icon: string;
  prompt: string;
}

export interface Source {
  id: string;
  name: string;
  progress: number;
  size: number;
  type: 'FILE' | 'WEBFILE';
}

export enum AgentType {
  FURY = 'fury',
  ARTHUR = 'arthur',
  TREBEK = 'trebek',
  NURLAN = 'nurlan',
  OLEG = 'oleg',
  ELVIRA = 'elvira',
  RECRUITER = 'recruiter',
  CALLS = 'calls',
}

export interface Insight {
  id: string;
  content: string;
  type: 'image' | 'chart';
}

export interface AgentData {
  id: string;
  name: string;
  type: AgentType;
  title: string;
  quickActions: QuickAction[];
  loadingMessages: string[];
  status: string;
  language: string;
  progress?: number;
  creationStep?: string;
  ownerId?: string;
  sources: Source[];
  systemPrompt?: string;
  isShareable?: boolean;
  schema?: any;
  logoUrl?: string;
  latestInsight?: Insight;
  recentWorkspace: {
    id: string;
  };
}

export type CreateAgentDto = {
  token: string;
  files: File[];
  links: string[];
  agentType: AgentType;
  language: string;
};

export const createAgent = async (
  agentData: CreateAgentDto,
  onProgress?: (progress: number) => void
): Promise<string> => {
  const init_response = await backendApiInstance.post(
    '/api/agent/',
    {
      type: agentData.agentType,
      language: agentData.language,
    },
    {
      headers: {
        Authorization: `Bearer ${agentData.token}`,
      },
    }
  );
  const agent_id = init_response.data.agent_id;

  const totalUploads = agentData.links.length + agentData.files.length;
  const endpoint =
    totalUploads === 1 && agentData.agentType === 'arthur'
      ? 'one/file'
      : 'files';
  // const endpoint = 'files';

  let completedUploads = 0;

  // Process links in one go
  const linkBatchSize = 1000;
  for (let i = 0; i < agentData.links.length; i += linkBatchSize) {
    const linkFormData = new FormData();
    let currentLinkCount = 0;
    agentData.links.slice(i, i + linkBatchSize).forEach((link) => {
      linkFormData.append('links', link);
      currentLinkCount += 1;
    });
    await backendApiInstance.post(
      `/api/agent/${agent_id}/${endpoint}`,
      linkFormData,
      {
        headers: {
          'Content-Type': 'multipart/form-data',
          Authorization: `Bearer ${agentData.token}`,
        },
      }
    );
    completedUploads += currentLinkCount;
    onProgress?.(Math.round((completedUploads / totalUploads) * 100));
  }

  // Process files in batches
  const fileBatchSize = 2;
  for (let i = 0; i < agentData.files.length; i += fileBatchSize) {
    const batchPromises = agentData.files
      .slice(i, i + fileBatchSize)
      .map((file) => {
        const fileFormData = new FormData();
        fileFormData.append('files', file);
        return backendApiInstance
          .post(`/api/agent/${agent_id}/${endpoint}`, fileFormData, {
            headers: {
              'Content-Type': 'multipart/form-data',
              Authorization: `Bearer ${agentData.token}`,
            },
          })
          .then(() => {
            completedUploads++;
            onProgress?.(Math.round((completedUploads / totalUploads) * 100));
          });
      });
    await Promise.all(batchPromises);
  }

  return agent_id;
};

export interface UploadOptions {
  token: string;
  onProgress?: (progress: number) => void;
}

export const uploadLinks = async (
  agentId: string,
  links: string[],
  options: UploadOptions
): Promise<void> => {
  const { token, onProgress } = options;
  const linkBatchSize = 1000;
  let completedUploads = 0;

  for (let i = 0; i < links.length; i += linkBatchSize) {
    const linkFormData = new FormData();
    const currentBatch = links.slice(i, i + linkBatchSize);

    currentBatch.forEach((link) => linkFormData.append('links', link));

    await backendApiInstance.post(`/api/agent/${agentId}/files`, linkFormData, {
      headers: {
        'Content-Type': 'multipart/form-data',
        Authorization: `Bearer ${token}`,
      },
    });

    completedUploads += currentBatch.length;
    onProgress?.(Math.round((completedUploads / links.length) * 100));
  }
};

export const uploadFiles = async (
  agentId: string,
  files: File[],
  options: UploadOptions
): Promise<void> => {
  const { token, onProgress } = options;
  const fileBatchSize = 2;
  let completedUploads = 0;

  for (let i = 0; i < files.length; i += fileBatchSize) {
    const currentBatch = files.slice(i, i + fileBatchSize);

    const batchPromises = currentBatch.map((file) => {
      const fileFormData = new FormData();
      fileFormData.append('files', file);

      return backendApiInstance.post(
        `/api/agent/${agentId}/files`,
        fileFormData,
        {
          headers: {
            'Content-Type': 'multipart/form-data',
            Authorization: `Bearer ${token}`,
          },
        }
      );
    });

    await Promise.all(batchPromises);
    completedUploads += currentBatch.length;
    onProgress?.(Math.round((completedUploads / files.length) * 100));
  }
};

export const changeAgentVisibility = async (
  token: string,
  agentId: string,
  isPublic: boolean
): Promise<boolean> => {
  try {
    const response = await backendApiInstance.post(
      '/api/agent/share/',
      {
        agent_id: agentId,
        is_shareable: isPublic,
      },
      {
        headers: {
          Authorization: `Bearer ${token}`,
        },
      }
    );

    return response.data.is_shareable;
  } catch (error: any) {
    if (error.response && error.response.status === 403) {
      const errorMessage = error.response.data?.detail || 'Access Denied';
      throw { message: errorMessage, status: 403 };
    } else {
      throw new Error('Failed to change agent visibility');
    }
  }
};

export const getAgent = async (
  agentId: string,
  token: string
): Promise<AgentData | null> => {
  try {
    const response = await backendApiInstance.get(`/api/agent/${agentId}`, {
      headers: { Authorization: `Bearer ${token}` },
    });

    let loadingMessage = '';

    const agentCreationStatus = response.data.status;
    switch (agentCreationStatus) {
      case 'draft':
        loadingMessage = 'Initialized...';
        break;
      case 'parsing_files':
        loadingMessage = 'Step 2 of 2: Parsing files...';
        break;
      case 'spotted_more_files':
        loadingMessage = 'Step 2 of 2: Crawling URLs...';
        break;
      case 'crafting_agent':
        loadingMessage = 'Step 2 of 2: Crafting agent...';
        break;
      case 'preparing_rag':
        loadingMessage = 'Step 2 of 2: Agent reads your data...';
        break;
      case 'ready':
        loadingMessage = 'Agent ready!';
        break;
      default:
        loadingMessage = 'Waiting for agent...';
    }

    const agent: AgentData = {
      ...response.data,
      id: response.data.agent_id,
      logoUrl: response.data.logo_url,
      loadingMessages: response.data.loading_messages,
      creationStep: loadingMessage,
      progress: response.data.progress,
      ownerId: response.data.clerk_user_id,
      isShareable: response.data.is_shareable,
      quickActions: response.data.quick_actions,
      sources: response.data.sources,
      systemPrompt: response.data.system_prompt,
      type: response.data.type,
      latestInsight: response.data.latest_insight,
    };

    return agent;
  } catch (e: any) {
    if (axios.isAxiosError(e) && e.response) {
      if (e.response.status === 404) {
        throw new Error('Agent not found');
      } else {
        throw new Error(`Failed to fetch agent: ${e.response.statusText}`);
      }
    }
    throw new Error('Failed to fetch agent due to network or unknown error');
  }
};

export const getAgentsByUser = async (token: string): Promise<AgentData[]> => {
  const response = await backendApiInstance.get(`/api/agents/`, {
    headers: { Authorization: `Bearer ${token}` },
  });

  const agentData = response.data.map((agent: any) => ({
    id: agent.agent_id,
    name: agent.name,
    title: agent.title,
    isShareable: agent.is_shareable,
    language: agent.language,
    recentWorkspace: agent.recent_workspace,
  }));

  return agentData;
};

export const getTopAgents = async (token: string) => {
  const response = await backendApiInstance.get('/api/agent/top/', {
    headers: { Authorization: `Bearer ${token}` },
  });

  const agents = response.data.map((agent: any) => ({
    id: agent.agent_id,
    name: agent.name,
    title: agent.title,
    files: agent.files.map((file: any) => ({
      name: file.file_name,
      size: file.size,
    })),
  }));

  return agents;
};
