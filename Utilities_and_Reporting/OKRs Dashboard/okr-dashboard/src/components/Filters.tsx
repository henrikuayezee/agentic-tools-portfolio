import type { FilterState } from '../types';

interface FiltersProps {
  filters: FilterState;
  setFilters: (filters: FilterState) => void;
  annotators: string[];
  projects: string[];
}

export const Filters = ({ filters, setFilters, annotators, projects }: FiltersProps) => {
  const handleAnnotatorChange = (annotator: string) => {
    const newAnnotators = filters.annotators.includes(annotator)
      ? filters.annotators.filter((a) => a !== annotator)
      : [...filters.annotators, annotator];
    setFilters({ ...filters, annotators: newAnnotators });
  };

  const handleProjectChange = (project: string) => {
    const newProjects = filters.projects.includes(project)
      ? filters.projects.filter((p) => p !== project)
      : [...filters.projects, project];
    setFilters({ ...filters, projects: newProjects });
  };

  const clearFilters = () => {
    setFilters({
      annotators: [],
      projects: [],
      dateRange: { start: null, end: null },
      searchTerm: '',
      minScore: 0,
      maxScore: 100,
    });
  };

  const activeFilterCount =
    filters.annotators.length +
    filters.projects.length +
    (filters.dateRange.start ? 1 : 0) +
    (filters.searchTerm ? 1 : 0);

  return (
    <div className="bg-white rounded-lg shadow-md p-6 mb-6">
      <div className="flex items-center justify-between mb-4">
        <h2 className="text-lg font-semibold text-gray-900">Filters</h2>
        {activeFilterCount > 0 && (
          <button
            onClick={clearFilters}
            className="text-sm text-blue-600 hover:text-blue-800 font-medium"
          >
            Clear All ({activeFilterCount})
          </button>
        )}
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
        {/* Search */}
        <div>
          <label className="block text-sm font-medium text-gray-700 mb-2">
            Search
          </label>
          <input
            type="text"
            placeholder="Search annotators or projects..."
            value={filters.searchTerm}
            onChange={(e) => setFilters({ ...filters, searchTerm: e.target.value })}
            className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
          />
        </div>

        {/* Annotators Multi-select */}
        <div>
          <label className="block text-sm font-medium text-gray-700 mb-2">
            Annotators ({filters.annotators.length} selected)
          </label>
          <div className="relative">
            <details className="group">
              <summary className="cursor-pointer list-none px-3 py-2 border border-gray-300 rounded-md bg-white hover:bg-gray-50">
                <span className="text-sm text-gray-700">
                  {filters.annotators.length > 0
                    ? `${filters.annotators.length} selected`
                    : 'All Annotators'}
                </span>
              </summary>
              <div className="absolute z-10 mt-1 w-full bg-white border border-gray-300 rounded-md shadow-lg max-h-60 overflow-y-auto">
                {annotators.map((annotator) => (
                  <label
                    key={annotator}
                    className="flex items-center px-3 py-2 hover:bg-gray-50 cursor-pointer"
                  >
                    <input
                      type="checkbox"
                      checked={filters.annotators.includes(annotator)}
                      onChange={() => handleAnnotatorChange(annotator)}
                      className="mr-2 rounded border-gray-300 text-blue-600 focus:ring-blue-500"
                    />
                    <span className="text-sm text-gray-700">{annotator}</span>
                  </label>
                ))}
              </div>
            </details>
          </div>
        </div>

        {/* Projects Multi-select */}
        <div>
          <label className="block text-sm font-medium text-gray-700 mb-2">
            Projects ({filters.projects.length} selected)
          </label>
          <div className="relative">
            <details className="group">
              <summary className="cursor-pointer list-none px-3 py-2 border border-gray-300 rounded-md bg-white hover:bg-gray-50">
                <span className="text-sm text-gray-700">
                  {filters.projects.length > 0
                    ? `${filters.projects.length} selected`
                    : 'All Projects'}
                </span>
              </summary>
              <div className="absolute z-10 mt-1 w-full bg-white border border-gray-300 rounded-md shadow-lg max-h-60 overflow-y-auto">
                {projects.map((project) => (
                  <label
                    key={project}
                    className="flex items-center px-3 py-2 hover:bg-gray-50 cursor-pointer"
                  >
                    <input
                      type="checkbox"
                      checked={filters.projects.includes(project)}
                      onChange={() => handleProjectChange(project)}
                      className="mr-2 rounded border-gray-300 text-blue-600 focus:ring-blue-500"
                    />
                    <span className="text-sm text-gray-700">{project}</span>
                  </label>
                ))}
              </div>
            </details>
          </div>
        </div>

        {/* Score Range */}
        <div>
          <label className="block text-sm font-medium text-gray-700 mb-2">
            Score Range: {filters.minScore} - {filters.maxScore}
          </label>
          <div className="flex items-center gap-2">
            <input
              type="number"
              min="0"
              max="100"
              value={filters.minScore}
              onChange={(e) =>
                setFilters({ ...filters, minScore: Number(e.target.value) })
              }
              className="w-20 px-2 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
            />
            <span className="text-gray-500">to</span>
            <input
              type="number"
              min="0"
              max="100"
              value={filters.maxScore}
              onChange={(e) =>
                setFilters({ ...filters, maxScore: Number(e.target.value) })
              }
              className="w-20 px-2 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
            />
          </div>
        </div>
      </div>

      {/* Date Range */}
      <div className="mt-4 grid grid-cols-1 md:grid-cols-2 gap-4">
        <div>
          <label className="block text-sm font-medium text-gray-700 mb-2">
            Start Date
          </label>
          <input
            type="date"
            value={filters.dateRange.start?.toISOString().split('T')[0] || ''}
            onChange={(e) =>
              setFilters({
                ...filters,
                dateRange: {
                  ...filters.dateRange,
                  start: e.target.value ? new Date(e.target.value) : null,
                },
              })
            }
            className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
          />
        </div>
        <div>
          <label className="block text-sm font-medium text-gray-700 mb-2">
            End Date
          </label>
          <input
            type="date"
            value={filters.dateRange.end?.toISOString().split('T')[0] || ''}
            onChange={(e) =>
              setFilters({
                ...filters,
                dateRange: {
                  ...filters.dateRange,
                  end: e.target.value ? new Date(e.target.value) : null,
                },
              })
            }
            className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
          />
        </div>
      </div>
    </div>
  );
};
