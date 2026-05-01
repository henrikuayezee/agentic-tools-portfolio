import { useMemo } from 'react';
import {
  useReactTable,
  getCoreRowModel,
  getSortedRowModel,
  getPaginationRowModel,
  flexRender,
} from '@tanstack/react-table';
import type { SortingState, ColumnDef, OnChangeFn } from '@tanstack/react-table';
import type { PerformanceData } from '../types';
import { format } from 'date-fns';

interface DataTableProps {
  data: PerformanceData[];
  sorting: SortingState;
  setSorting: OnChangeFn<SortingState>;
}

export const DataTable = ({ data, sorting, setSorting }: DataTableProps) => {
  const columns = useMemo<ColumnDef<PerformanceData>[]>(
    () => [
      {
        accessorKey: 'annotator_name',
        header: 'Annotator',
        cell: (info) => (
          <div className="font-medium text-gray-900">{info.getValue() as string}</div>
        ),
      },
      {
        accessorKey: 'project_name',
        header: 'Project',
        cell: (info) => (
          <div className="text-gray-700">{info.getValue() as string}</div>
        ),
      },
      {
        accessorKey: 'date_uploaded',
        header: 'Date',
        cell: (info) => {
          const date = new Date(info.getValue() as string);
          return (
            <div className="text-gray-600">
              {format(date, 'MMM dd, yyyy')}
            </div>
          );
        },
      },
      {
        accessorKey: 'obj1_quality',
        header: 'Quality',
        cell: (info) => (
          <div className="text-center">
            <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-blue-100 text-blue-800">
              {info.getValue() as number}/40
            </span>
          </div>
        ),
      },
      {
        accessorKey: 'obj2_efficiency',
        header: 'Efficiency',
        cell: (info) => (
          <div className="text-center">
            <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-green-100 text-green-800">
              {info.getValue() as number}/30
            </span>
          </div>
        ),
      },
      {
        accessorKey: 'obj3_reliability',
        header: 'Reliability',
        cell: (info) => (
          <div className="text-center">
            <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-purple-100 text-purple-800">
              {info.getValue() as number}/10
            </span>
          </div>
        ),
      },
      {
        accessorKey: 'obj4_attendance',
        header: 'Attendance',
        cell: (info) => (
          <div className="text-center">
            <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-yellow-100 text-yellow-800">
              {info.getValue() as number}/10
            </span>
          </div>
        ),
      },
      {
        accessorKey: 'obj5_punctuality',
        header: 'Punctuality',
        cell: (info) => (
          <div className="text-center">
            <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-pink-100 text-pink-800">
              {info.getValue() as number}/10
            </span>
          </div>
        ),
      },
      {
        accessorKey: 'total_score',
        header: 'Total Score',
        cell: (info) => {
          const score = info.getValue() as number;
          const bgColor =
            score >= 90 ? 'bg-green-600' :
            score >= 80 ? 'bg-blue-600' :
            score >= 70 ? 'bg-yellow-600' :
            'bg-red-600';
          return (
            <div className="text-center">
              <span className={`inline-flex items-center px-3 py-1 rounded-full text-sm font-bold text-white ${bgColor}`}>
                {score}
              </span>
            </div>
          );
        },
      },
    ],
    []
  );

  const table = useReactTable({
    data,
    columns,
    state: {
      sorting,
    },
    onSortingChange: setSorting,
    getCoreRowModel: getCoreRowModel(),
    getSortedRowModel: getSortedRowModel(),
    getPaginationRowModel: getPaginationRowModel(),
    initialState: {
      pagination: {
        pageSize: 20,
      },
    },
  });

  return (
    <div className="bg-white rounded-lg shadow-md overflow-hidden">
      <div className="overflow-x-auto">
        <table className="min-w-full divide-y divide-gray-200">
          <thead className="bg-gray-50">
            {table.getHeaderGroups().map((headerGroup) => (
              <tr key={headerGroup.id}>
                {headerGroup.headers.map((header) => (
                  <th
                    key={header.id}
                    className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider cursor-pointer hover:bg-gray-100 select-none"
                    onClick={header.column.getToggleSortingHandler()}
                  >
                    <div className="flex items-center gap-2">
                      {flexRender(
                        header.column.columnDef.header,
                        header.getContext()
                      )}
                      {{
                        asc: ' 🔼',
                        desc: ' 🔽',
                      }[header.column.getIsSorted() as string] ?? null}
                    </div>
                  </th>
                ))}
              </tr>
            ))}
          </thead>
          <tbody className="bg-white divide-y divide-gray-200">
            {table.getRowModel().rows.map((row) => (
              <tr key={row.id} className="hover:bg-gray-50 transition-colors">
                {row.getVisibleCells().map((cell) => (
                  <td key={cell.id} className="px-6 py-4 whitespace-nowrap text-sm">
                    {flexRender(cell.column.columnDef.cell, cell.getContext())}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {/* Pagination */}
      <div className="bg-gray-50 px-6 py-4 flex items-center justify-between border-t border-gray-200">
        <div className="flex items-center gap-2">
          <button
            onClick={() => table.setPageIndex(0)}
            disabled={!table.getCanPreviousPage()}
            className="px-3 py-1 text-sm font-medium text-gray-700 bg-white border border-gray-300 rounded-md hover:bg-gray-50 disabled:opacity-50 disabled:cursor-not-allowed"
          >
            {'<<'}
          </button>
          <button
            onClick={() => table.previousPage()}
            disabled={!table.getCanPreviousPage()}
            className="px-3 py-1 text-sm font-medium text-gray-700 bg-white border border-gray-300 rounded-md hover:bg-gray-50 disabled:opacity-50 disabled:cursor-not-allowed"
          >
            {'<'}
          </button>
          <button
            onClick={() => table.nextPage()}
            disabled={!table.getCanNextPage()}
            className="px-3 py-1 text-sm font-medium text-gray-700 bg-white border border-gray-300 rounded-md hover:bg-gray-50 disabled:opacity-50 disabled:cursor-not-allowed"
          >
            {'>'}
          </button>
          <button
            onClick={() => table.setPageIndex(table.getPageCount() - 1)}
            disabled={!table.getCanNextPage()}
            className="px-3 py-1 text-sm font-medium text-gray-700 bg-white border border-gray-300 rounded-md hover:bg-gray-50 disabled:opacity-50 disabled:cursor-not-allowed"
          >
            {'>>'}
          </button>
        </div>
        <div className="text-sm text-gray-700">
          Page {table.getState().pagination.pageIndex + 1} of {table.getPageCount()} | Total: {data.length} records
        </div>
      </div>
    </div>
  );
};
