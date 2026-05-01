import { useMemo } from 'react';
import {
  LineChart,
  Line,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer,
} from 'recharts';
import type { PerformanceData } from '../types';
import { format } from 'date-fns';

interface AnalyticsViewProps {
  data: PerformanceData[];
}

export const AnalyticsView = ({ data }: AnalyticsViewProps) => {
  // Calculate average scores by date
  const trendData = useMemo(() => {
    const groupedByDate = data.reduce((acc, item) => {
      const date = format(new Date(item.date_uploaded), 'MMM dd');
      if (!acc[date]) {
        acc[date] = { date, scores: [], count: 0 };
      }
      acc[date].scores.push(item.total_score);
      acc[date].count++;
      return acc;
    }, {} as Record<string, { date: string; scores: number[]; count: number }>);

    return Object.values(groupedByDate)
      .map((item) => ({
        date: item.date,
        avgScore: Math.round(
          item.scores.reduce((sum, score) => sum + score, 0) / item.count
        ),
        count: item.count,
      }))
      .sort((a, b) => a.date.localeCompare(b.date));
  }, [data]);

  // Calculate average scores by annotator
  const annotatorData = useMemo(() => {
    const groupedByAnnotator = data.reduce((acc, item) => {
      const name = item.annotator_name;
      if (!acc[name]) {
        acc[name] = {
          name,
          quality: [],
          efficiency: [],
          reliability: [],
          attendance: [],
          punctuality: [],
          total: [],
        };
      }
      acc[name].quality.push(item.obj1_quality);
      acc[name].efficiency.push(item.obj2_efficiency);
      acc[name].reliability.push(item.obj3_reliability);
      acc[name].attendance.push(item.obj4_attendance);
      acc[name].punctuality.push(item.obj5_punctuality);
      acc[name].total.push(item.total_score);
      return acc;
    }, {} as Record<string, any>);

    return Object.values(groupedByAnnotator)
      .map((item: any) => ({
        name: item.name,
        quality: Math.round(
          item.quality.reduce((sum: number, val: number) => sum + val, 0) / item.quality.length
        ),
        efficiency: Math.round(
          item.efficiency.reduce((sum: number, val: number) => sum + val, 0) / item.efficiency.length
        ),
        reliability: Math.round(
          item.reliability.reduce((sum: number, val: number) => sum + val, 0) / item.reliability.length
        ),
        attendance: Math.round(
          item.attendance.reduce((sum: number, val: number) => sum + val, 0) / item.attendance.length
        ),
        punctuality: Math.round(
          item.punctuality.reduce((sum: number, val: number) => sum + val, 0) / item.punctuality.length
        ),
        avgTotal: Math.round(
          item.total.reduce((sum: number, val: number) => sum + val, 0) / item.total.length
        ),
      }))
      .sort((a, b) => b.avgTotal - a.avgTotal)
      .slice(0, 10); // Top 10 performers
  }, [data]);

  // Calculate project statistics
  const projectData = useMemo(() => {
    const groupedByProject = data.reduce((acc, item) => {
      const name = item.project_name;
      if (!acc[name]) {
        acc[name] = { name, scores: [], count: 0 };
      }
      acc[name].scores.push(item.total_score);
      acc[name].count++;
      return acc;
    }, {} as Record<string, { name: string; scores: number[]; count: number }>);

    return Object.values(groupedByProject)
      .map((item) => ({
        name: item.name,
        avgScore: Math.round(
          item.scores.reduce((sum, score) => sum + score, 0) / item.count
        ),
        count: item.count,
      }))
      .sort((a, b) => b.avgScore - a.avgScore);
  }, [data]);

  // Calculate overall statistics
  const stats = useMemo(() => {
    if (data.length === 0) return { avg: 0, min: 0, max: 0, total: 0 };
    const scores = data.map((d) => d.total_score);
    return {
      avg: Math.round(scores.reduce((sum, score) => sum + score, 0) / scores.length),
      min: Math.min(...scores),
      max: Math.max(...scores),
      total: data.length,
    };
  }, [data]);

  return (
    <div className="space-y-6">
      {/* Summary Statistics */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        <div className="bg-white rounded-lg shadow-md p-6">
          <div className="text-sm font-medium text-gray-500 uppercase">Total Records</div>
          <div className="mt-2 text-3xl font-bold text-gray-900">{stats.total}</div>
        </div>
        <div className="bg-white rounded-lg shadow-md p-6">
          <div className="text-sm font-medium text-gray-500 uppercase">Average Score</div>
          <div className="mt-2 text-3xl font-bold text-blue-600">{stats.avg}</div>
        </div>
        <div className="bg-white rounded-lg shadow-md p-6">
          <div className="text-sm font-medium text-gray-500 uppercase">Highest Score</div>
          <div className="mt-2 text-3xl font-bold text-green-600">{stats.max}</div>
        </div>
        <div className="bg-white rounded-lg shadow-md p-6">
          <div className="text-sm font-medium text-gray-500 uppercase">Lowest Score</div>
          <div className="mt-2 text-3xl font-bold text-red-600">{stats.min}</div>
        </div>
      </div>

      {/* Performance Trend Over Time */}
      <div className="bg-white rounded-lg shadow-md p-6">
        <h3 className="text-lg font-semibold text-gray-900 mb-4">
          Performance Trend Over Time
        </h3>
        <ResponsiveContainer width="100%" height={300}>
          <LineChart data={trendData}>
            <CartesianGrid strokeDasharray="3 3" />
            <XAxis dataKey="date" />
            <YAxis domain={[0, 100]} />
            <Tooltip />
            <Legend />
            <Line
              type="monotone"
              dataKey="avgScore"
              stroke="#3b82f6"
              strokeWidth={2}
              name="Average Score"
            />
          </LineChart>
        </ResponsiveContainer>
      </div>

      {/* Top Performers - Breakdown by Objective */}
      <div className="bg-white rounded-lg shadow-md p-6">
        <h3 className="text-lg font-semibold text-gray-900 mb-4">
          Top 10 Performers - Score Breakdown
        </h3>
        <ResponsiveContainer width="100%" height={400}>
          <BarChart data={annotatorData}>
            <CartesianGrid strokeDasharray="3 3" />
            <XAxis dataKey="name" angle={-45} textAnchor="end" height={120} />
            <YAxis />
            <Tooltip />
            <Legend />
            <Bar dataKey="quality" stackId="a" fill="#3b82f6" name="Quality (40)" />
            <Bar dataKey="efficiency" stackId="a" fill="#10b981" name="Efficiency (30)" />
            <Bar dataKey="reliability" stackId="a" fill="#8b5cf6" name="Reliability (10)" />
            <Bar dataKey="attendance" stackId="a" fill="#f59e0b" name="Attendance (10)" />
            <Bar dataKey="punctuality" stackId="a" fill="#ec4899" name="Punctuality (10)" />
          </BarChart>
        </ResponsiveContainer>
      </div>

      {/* Project Performance */}
      <div className="bg-white rounded-lg shadow-md p-6">
        <h3 className="text-lg font-semibold text-gray-900 mb-4">
          Average Score by Project
        </h3>
        <ResponsiveContainer width="100%" height={300}>
          <BarChart data={projectData} layout="vertical">
            <CartesianGrid strokeDasharray="3 3" />
            <XAxis type="number" domain={[0, 100]} />
            <YAxis dataKey="name" type="category" width={150} />
            <Tooltip />
            <Legend />
            <Bar dataKey="avgScore" fill="#3b82f6" name="Average Score" />
          </BarChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
};
