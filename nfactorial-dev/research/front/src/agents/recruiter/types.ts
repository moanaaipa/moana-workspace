export type CandidateStatus = 'extracted' | 'evaluated';

export type Candidate = {
  id: string;
  name: string;
  decision: 'Def yes' | 'Yes' | 'No' | 'Def no';
  decision_reasoning: string;
  candidate_data: any;
  evaluation: any;
  status: CandidateStatus;
};
