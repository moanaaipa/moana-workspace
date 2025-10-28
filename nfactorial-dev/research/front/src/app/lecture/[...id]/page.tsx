import { LectureComponent } from '../page';

export default function LectureViewPage({
  params,
}: {
  params: { id: string[] };
}) {
  const videoId = params.id[0];
  return <LectureComponent videoId={videoId} />;
}
