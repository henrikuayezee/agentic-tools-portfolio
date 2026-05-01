import Papa from 'papaparse';
import type { PerformanceData } from '../types';

export const loadCSVData = async (): Promise<PerformanceData[]> => {
  const response = await fetch('/data.csv');
  const csvText = await response.text();

  return new Promise((resolve, reject) => {
    Papa.parse<PerformanceData>(csvText, {
      header: true,
      dynamicTyping: true,
      skipEmptyLines: true,
      complete: (results) => {
        resolve(results.data);
      },
      error: (error: Error) => {
        reject(error);
      },
    });
  });
};

export const getUniqueAnnotators = (data: PerformanceData[]): string[] => {
  const annotators = new Set(data.map(item => item.annotator_name));
  return Array.from(annotators).sort();
};

export const getUniqueProjects = (data: PerformanceData[]): string[] => {
  const projects = new Set(data.map(item => item.project_name));
  return Array.from(projects).sort();
};

export const filterData = (
  data: PerformanceData[],
  filters: {
    annotators: string[];
    projects: string[];
    dateRange: { start: Date | null; end: Date | null };
    searchTerm: string;
    minScore: number;
    maxScore: number;
  }
): PerformanceData[] => {
  return data.filter(item => {
    // Annotator filter
    if (filters.annotators.length > 0 && !filters.annotators.includes(item.annotator_name)) {
      return false;
    }

    // Project filter
    if (filters.projects.length > 0 && !filters.projects.includes(item.project_name)) {
      return false;
    }

    // Date range filter
    if (filters.dateRange.start || filters.dateRange.end) {
      const itemDate = new Date(item.date_uploaded);
      if (filters.dateRange.start && itemDate < filters.dateRange.start) return false;
      if (filters.dateRange.end && itemDate > filters.dateRange.end) return false;
    }

    // Score filter
    if (item.total_score < filters.minScore || item.total_score > filters.maxScore) {
      return false;
    }

    // Search term filter
    if (filters.searchTerm) {
      const searchLower = filters.searchTerm.toLowerCase();
      return (
        item.annotator_name.toLowerCase().includes(searchLower) ||
        item.project_name.toLowerCase().includes(searchLower)
      );
    }

    return true;
  });
};
