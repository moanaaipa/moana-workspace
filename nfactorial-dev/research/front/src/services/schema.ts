import backendApiInstance from '.';

export const submitSchema = async (
  token: string,
  chatId: string,
  schema: any
) => {
  const response = await backendApiInstance.post(
    '/api/submit_schema',
    {
      workspace_id: chatId,
      schema: schema,
    },
    {
      headers: {
        Authorization: `Bearer ${token}`,
      },
    }
  );

  return response.data;
};
