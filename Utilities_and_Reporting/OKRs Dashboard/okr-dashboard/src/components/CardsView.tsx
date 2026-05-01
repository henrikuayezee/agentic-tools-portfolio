import type { PerformanceData } from '../types';
import { format } from 'date-fns';

interface CardsViewProps {
  data: PerformanceData[];
}

export const CardsView = ({ data }: CardsViewProps) => {
  const getScoreColor = (score: number) => {
    if (score >= 90) return 'bg-green-100 border-green-500 text-green-800';
    if (score >= 80) return 'bg-blue-100 border-blue-500 text-blue-800';
    if (score >= 70) return 'bg-yellow-100 border-yellow-500 text-yellow-800';
    return 'bg-red-100 border-red-500 text-red-800';
  };

  return (
    <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
      {data.map((item) => (
        <div
          key={item.id}
          className={`bg-white rounded-lg shadow-md overflow-hidden border-l-4 ${getScoreColor(
            item.total_score
          ).split(' ')[1]}`}
        >
          <div className="p-6">
            {/* Header */}
            <div className="flex items-start justify-between mb-4">
              <div>
                <h3 className="text-lg font-semibold text-gray-900">
                  {item.annotator_name}
                </h3>
                <p className="text-sm text-gray-500">{item.project_name}</p>
              </div>
              <div
                className={`px-3 py-1 rounded-full text-lg font-bold ${getScoreColor(
                  item.total_score
                )}`}
              >
                {item.total_score}
              </div>
            </div>

            {/* Date */}
            <div className="text-xs text-gray-500 mb-4">
              {format(new Date(item.date_uploaded), 'MMMM dd, yyyy')}
            </div>

            {/* Score Breakdown */}
            <div className="space-y-2">
              <div className="flex items-center justify-between">
                <span className="text-sm text-gray-600">Quality</span>
                <div className="flex items-center gap-2">
                  <div className="w-24 h-2 bg-gray-200 rounded-full overflow-hidden">
                    <div
                      className="h-full bg-blue-500"
                      style={{ width: `${(item.obj1_quality / 40) * 100}%` }}
                    />
                  </div>
                  <span className="text-sm font-medium text-gray-900 w-12 text-right">
                    {item.obj1_quality}/40
                  </span>
                </div>
              </div>

              <div className="flex items-center justify-between">
                <span className="text-sm text-gray-600">Efficiency</span>
                <div className="flex items-center gap-2">
                  <div className="w-24 h-2 bg-gray-200 rounded-full overflow-hidden">
                    <div
                      className="h-full bg-green-500"
                      style={{ width: `${(item.obj2_efficiency / 30) * 100}%` }}
                    />
                  </div>
                  <span className="text-sm font-medium text-gray-900 w-12 text-right">
                    {item.obj2_efficiency}/30
                  </span>
                </div>
              </div>

              <div className="flex items-center justify-between">
                <span className="text-sm text-gray-600">Reliability</span>
                <div className="flex items-center gap-2">
                  <div className="w-24 h-2 bg-gray-200 rounded-full overflow-hidden">
                    <div
                      className="h-full bg-purple-500"
                      style={{ width: `${(item.obj3_reliability / 10) * 100}%` }}
                    />
                  </div>
                  <span className="text-sm font-medium text-gray-900 w-12 text-right">
                    {item.obj3_reliability}/10
                  </span>
                </div>
              </div>

              <div className="flex items-center justify-between">
                <span className="text-sm text-gray-600">Attendance</span>
                <div className="flex items-center gap-2">
                  <div className="w-24 h-2 bg-gray-200 rounded-full overflow-hidden">
                    <div
                      className="h-full bg-yellow-500"
                      style={{ width: `${(item.obj4_attendance / 10) * 100}%` }}
                    />
                  </div>
                  <span className="text-sm font-medium text-gray-900 w-12 text-right">
                    {item.obj4_attendance}/10
                  </span>
                </div>
              </div>

              <div className="flex items-center justify-between">
                <span className="text-sm text-gray-600">Punctuality</span>
                <div className="flex items-center gap-2">
                  <div className="w-24 h-2 bg-gray-200 rounded-full overflow-hidden">
                    <div
                      className="h-full bg-pink-500"
                      style={{ width: `${(item.obj5_punctuality / 10) * 100}%` }}
                    />
                  </div>
                  <span className="text-sm font-medium text-gray-900 w-12 text-right">
                    {item.obj5_punctuality}/10
                  </span>
                </div>
              </div>
            </div>
          </div>
        </div>
      ))}
    </div>
  );
};
