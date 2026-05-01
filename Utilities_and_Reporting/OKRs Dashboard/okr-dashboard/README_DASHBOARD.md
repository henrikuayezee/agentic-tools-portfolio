# OKR Performance Dashboard

An interactive, highly customizable dashboard for tracking annotator KPI performance metrics.

## Features

### 4 Interactive Views

1. **Table View**
   - Sortable columns (click any header to sort ascending/descending)
   - Color-coded scores with badges
   - Pagination (20 records per page)
   - Easy-to-read formatted dates

2. **Cards View**
   - Individual performance cards for each entry
   - Visual progress bars for each KPI metric
   - Color-coded borders based on total score

3. **Analytics View**
   - Performance trend line chart over time
   - Top 10 performers with stacked bar breakdown
   - Project comparison horizontal bar chart
   - Summary statistics cards

4. **Leaderboard View**
   - Ranked list of all annotators
   - Medal awards for top 3 performers
   - Average, best, and lowest scores
   - Visual score range indicators

### Advanced Filtering

- **Search**: Filter by annotator or project name
- **Multi-Select Annotators**: Select multiple annotators to view
- **Multi-Select Projects**: Select multiple projects to view
- **Date Range**: Filter by start and end dates
- **Score Range**: Filter by minimum and maximum scores (0-100)
- **Clear All**: Reset all filters with one click

### KPI Metrics Tracked

- **Quality**: Max 40 points
- **Efficiency**: Max 30 points
- **Reliability**: Max 10 points
- **Attendance**: Max 10 points
- **Punctuality**: Max 10 points
- **Total Score**: Max 100 points

### Color Coding

- **Green** (90-100): Excellent performance
- **Blue** (80-89): Good performance
- **Yellow** (70-79): Satisfactory performance
- **Red** (Below 70): Needs improvement

## Getting Started

### Prerequisites

- Node.js (v18 or higher)
- npm (comes with Node.js)

### Installation

1. Navigate to the dashboard directory:
   ```bash
   cd okr-dashboard
   ```

2. Install dependencies (already done):
   ```bash
   npm install
   ```

### Running the Dashboard

Start the development server:
```bash
npm run dev
```

The dashboard will be available at: **http://localhost:5174/**

### Updating Data

To use new data:
1. Place your CSV file in the `public` folder
2. Rename it to `data.csv` (or update the path in `src/utils/dataLoader.ts`)
3. The CSV should have these columns:
   - id, month, year, date_uploaded
   - obj1_quality, obj2_efficiency, obj3_reliability, obj4_attendance, obj5_punctuality
   - total_score, annotator_id, project_id
   - annotator_name, project_name
   - last_modified, notes

## Technology Stack

- **React 18** with TypeScript
- **Vite** for fast development
- **TanStack Table v8** for advanced table features
- **Recharts** for interactive charts
- **Tailwind CSS** for styling
- **PapaParse** for CSV parsing
- **date-fns** for date formatting

## Tips for Use

1. **Sorting**: Click any column header in Table view to sort
2. **Filtering**: Use multiple filters together for precise data views
3. **Analytics**: Switch to Analytics view to see trends and patterns
4. **Leaderboard**: Quickly identify top and bottom performers
5. **Export**: Your browser can print any view to PDF (Ctrl+P)

## Building for Production

To create a production build:
```bash
npm run build
```

The built files will be in the `dist` folder.

To preview the production build:
```bash
npm run preview
```

## Customization

- **Colors**: Edit Tailwind classes in components
- **Metrics**: Modify the max values in components
- **Page Size**: Change `pageSize` in `DataTable.tsx`
- **Chart Styles**: Customize Recharts components in `AnalyticsView.tsx`

---

Built with React + TypeScript + Vite
