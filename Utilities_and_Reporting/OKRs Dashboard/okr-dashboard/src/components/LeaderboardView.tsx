import { useMemo } from 'react';
import type { PerformanceData } from '../types';

interface LeaderboardViewProps {
  data: PerformanceData[];
}

export const LeaderboardView = ({ data }: LeaderboardViewProps) => {
  const leaderboardData = useMemo(() => {
    const groupedByAnnotator = data.reduce((acc, item) => {
      const name = item.annotator_name;
      if (!acc[name]) {
        acc[name] = {
          name,
          scores: [],
          projects: new Set<string>(),
        };
      }
      acc[name].scores.push(item.total_score);
      acc[name].projects.add(item.project_name);
      return acc;
    }, {} as Record<string, { name: string; scores: number[]; projects: Set<string> }>);

    return Object.values(groupedByAnnotator)
      .map((item) => {
        const scores = item.scores;
        return {
          name: item.name,
          avgScore: Math.round(
            scores.reduce((sum, score) => sum + score, 0) / scores.length
          ),
          maxScore: Math.max(...scores),
          minScore: Math.min(...scores),
          totalEntries: scores.length,
          projects: Array.from(item.projects),
        };
      })
      .sort((a, b) => b.avgScore - a.avgScore);
  }, [data]);

  const getMedal = (index: number) => {
    if (index === 0) return '🥇';
    if (index === 1) return '🥈';
    if (index === 2) return '🥉';
    return `#${index + 1}`;
  };

  const getScoreColor = (score: number) => {
    if (score >= 90) return 'text-green-600 bg-green-50';
    if (score >= 80) return 'text-blue-600 bg-blue-50';
    if (score >= 70) return 'text-yellow-600 bg-yellow-50';
    return 'text-red-600 bg-red-50';
  };

  return (
    <div className="bg-white rounded-lg shadow-md overflow-hidden">
      <div className="px-6 py-4 bg-gradient-to-r from-blue-500 to-purple-600">
        <h2 className="text-2xl font-bold text-white">Top Performers Leaderboard</h2>
      </div>

      <div className="divide-y divide-gray-200">
        {leaderboardData.map((annotator, index) => (
          <div
            key={annotator.name}
            className={`px-6 py-4 hover:bg-gray-50 transition-colors ${
              index < 3 ? 'bg-gradient-to-r from-yellow-50 to-transparent' : ''
            }`}
          >
            <div className="flex items-center justify-between">
              {/* Rank and Name */}
              <div className="flex items-center gap-4 flex-1">
                <div className="text-2xl font-bold w-16 text-center">
                  {getMedal(index)}
                </div>
                <div className="flex-1">
                  <h3 className="text-lg font-semibold text-gray-900">
                    {annotator.name}
                  </h3>
                  <p className="text-sm text-gray-500">
                    {annotator.totalEntries} entries across {annotator.projects.length} project
                    {annotator.projects.length !== 1 ? 's' : ''}
                  </p>
                  <div className="mt-1 flex flex-wrap gap-1">
                    {annotator.projects.map((project) => (
                      <span
                        key={project}
                        className="text-xs bg-gray-100 text-gray-600 px-2 py-1 rounded"
                      >
                        {project}
                      </span>
                    ))}
                  </div>
                </div>
              </div>

              {/* Scores */}
              <div className="flex items-center gap-6">
                <div className="text-center">
                  <div className="text-xs text-gray-500 uppercase mb-1">Average</div>
                  <div
                    className={`text-2xl font-bold px-4 py-2 rounded-lg ${getScoreColor(
                      annotator.avgScore
                    )}`}
                  >
                    {annotator.avgScore}
                  </div>
                </div>
                <div className="text-center">
                  <div className="text-xs text-gray-500 uppercase mb-1">Best</div>
                  <div className="text-lg font-semibold text-green-600">
                    {annotator.maxScore}
                  </div>
                </div>
                <div className="text-center">
                  <div className="text-xs text-gray-500 uppercase mb-1">Lowest</div>
                  <div className="text-lg font-semibold text-red-600">
                    {annotator.minScore}
                  </div>
                </div>
              </div>
            </div>

            {/* Score Range Bar */}
            <div className="mt-3">
              <div className="relative w-full h-2 bg-gray-200 rounded-full overflow-hidden">
                <div
                  className="absolute h-full bg-gradient-to-r from-red-500 via-yellow-500 to-green-500"
                  style={{
                    left: `${annotator.minScore}%`,
                    width: `${annotator.maxScore - annotator.minScore}%`,
                  }}
                />
                <div
                  className="absolute w-1 h-4 -mt-1 bg-blue-600 rounded-full"
                  style={{ left: `${annotator.avgScore}%` }}
                  title={`Average: ${annotator.avgScore}`}
                />
              </div>
              <div className="flex justify-between text-xs text-gray-500 mt-1">
                <span>0</span>
                <span>50</span>
                <span>100</span>
              </div>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};
