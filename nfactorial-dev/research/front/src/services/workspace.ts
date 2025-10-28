import backendApiInstance from '.';

export const getWorkspace = async (token: string, workspaceId: string) => {
  const response = await backendApiInstance.get(
    `/api/workspaces/${workspaceId}`,
    {
      headers: { Authorization: `Bearer ${token}` },
    }
  );
  return response.data;
};

export const createChat = async (
  token: string,
  agentId: string
): Promise<string> => {
  const response = await backendApiInstance.post(
    `/api/agent/${agentId}/chat`,
    {},
    {
      headers: { Authorization: `Bearer ${token}` },
    }
  );
  const chatId = response.data.workspace_id;
  return chatId;
};
