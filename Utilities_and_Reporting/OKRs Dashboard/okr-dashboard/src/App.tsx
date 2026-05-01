import { useState, useEffect, useMemo } from 'react';
import type { SortingState } from '@tanstack/react-table';
import type { PerformanceData, ViewMode, FilterState } from './types';
import { loadCSVData, getUniqueAnnotators, getUniqueProjects, filterData } from './utils/dataLoader';
import { Filters } from './components/Filters';
import { DataTable } from './components/DataTable';
import { CardsView } from './components/CardsView';
import { AnalyticsView } from './components/AnalyticsView';
import { LeaderboardView } from './components/LeaderboardView';

function App() {
  const [data, setData] = useState<PerformanceData[]>([]);
  const [loading, setLoading] = useState(true);
  const [viewMode, setViewMode] = useState<ViewMode>('table');
  const [sorting, setSorting] = useState<SortingState>([]);
  const [filters, setFilters] = useState<FilterState>({
    annotators: [],
    projects: [],
    dateRange: { start: null, end: null },
    searchTerm: '',
    minScore: 0,
    maxScore: 100,
  });

  useEffect(() => {
    loadCSVData()
      .then((loadedData) => {
        setData(loadedData);
        setLoading(false);
      })
      .catch((error) => {
        console.error('Error loading data:', error);
        setLoading(false);
      });
  }, []);

  const annotators = useMemo(() => getUniqueAnnotators(data), [data]);
  const projects = useMemo(() => getUniqueProjects(data), [data]);
  const filteredData = useMemo(() => filterData(data, filters), [data, filters]);

  if (loading) {
    return (
      <div className="min-h-screen bg-gray-100 flex items-center justify-center">
        <div className="text-center">
          <div className="animate-spin rounded-full h-16 w-16 border-b-2 border-blue-600 mx-auto"></div>
          <p className="mt-4 text-gray-600 text-lg">Loading dashboard...</p>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gray-100">
      {/* Header */}
      <header className="bg-white shadow-sm">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-6">
          <div className="flex items-center justify-between">
            <div>
              <h1 className="text-3xl font-bold text-gray-900">
                OKR Performance Dashboard
              </h1>
              <p className="mt-1 text-sm text-gray-500">
                Annotator KPI tracking and analytics
              </p>
            </div>
            <div className="flex items-center gap-2">
              <button
                onClick={() => setViewMode('table')}
                className={`px-4 py-2 rounded-md text-sm font-medium transition-colors ${
                  viewMode === 'table'
                    ? 'bg-blue-600 text-white'
                    : 'bg-gray-200 text-gray-700 hover:bg-gray-300'
                }`}
              >
                Table
              </button>
              <button
                onClick={() => setViewMode('cards')}
                className={`px-4 py-2 rounded-md text-sm font-medium transition-colors ${
                  viewMode === 'cards'
                    ? 'bg-blue-600 text-white'
                    : 'bg-gray-200 text-gray-700 hover:bg-gray-300'
                }`}
              >
                Cards
              </button>
              <button
                onClick={() => setViewMode('analytics')}
                className={`px-4 py-2 rounded-md text-sm font-medium transition-colors ${
                  viewMode === 'analytics'
                    ? 'bg-blue-600 text-white'
                    : 'bg-gray-200 text-gray-700 hover:bg-gray-300'
                }`}
              >
                Analytics
              </button>
              <button
                onClick={() => setViewMode('leaderboard')}
                className={`px-4 py-2 rounded-md text-sm font-medium transition-colors ${
                  viewMode === 'leaderboard'
                    ? 'bg-blue-600 text-white'
                    : 'bg-gray-200 text-gray-700 hover:bg-gray-300'
                }`}
              >
                Leaderboard
              </button>
            </div>
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {/* Filters */}
        <Filters
          filters={filters}
          setFilters={setFilters}
          annotators={annotators}
          projects={projects}
        />

        {/* Results Count */}
        <div className="mb-4 text-sm text-gray-600">
          Showing {filteredData.length} of {data.length} records
        </div>

        {/* Views */}
        {viewMode === 'table' && (
          <DataTable data={filteredData} sorting={sorting} setSorting={setSorting} />
        )}
        {viewMode === 'cards' && <CardsView data={filteredData} />}
        {viewMode === 'analytics' && <AnalyticsView data={filteredData} />}
        {viewMode === 'leaderboard' && <LeaderboardView data={filteredData} />}
      </main>
    </div>
  );
}

export default App;
