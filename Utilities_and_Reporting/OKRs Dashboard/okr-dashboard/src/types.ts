export interface PerformanceData {
  id: number;
  month: number;
  year: number;
  date_uploaded: string;
  obj1_quality: number;
  obj2_efficiency: number;
  obj3_reliability: number;
  obj4_attendance: number;
  obj5_punctuality: number;
  total_score: number;
  last_modified: string;
  annotator_id: number;
  project_id: number;
  notes: string;
  annotator_name: string;
  project_name: string;
}

export type ViewMode = 'table' | 'cards' | 'analytics' | 'leaderboard';

export interface FilterState {
  annotators: string[];
  projects: string[];
  dateRange: {
    start: Date | null;
    end: Date | null;
  };
  searchTerm: string;
  minScore: number;
  maxScore: number;
}
