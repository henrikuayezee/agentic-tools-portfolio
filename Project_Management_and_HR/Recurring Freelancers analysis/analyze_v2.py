"""
Tool: Recurring Freelancers analysis
Category: Project Management and HR
Description: A component of the Recurring Freelancers analysis tool.
"""

import pandas as pd
import numpy as np
from datetime import datetime
import sys

try:
    print("Starting analysis...", file=sys.stderr)

    # Read the CSV file
    df = pd.read_csv('Recurring Freelancers - NEW SHEET!!!.csv')
    print(f"Loaded {len(df)} rows", file=sys.stderr)

    # Clean column names
    df.columns = df.columns.str.strip()
    print(f"Columns: {list(df.columns)}", file=sys.stderr)

    # Convert Amount payable to numeric
    df['Amount payable'] = pd.to_numeric(df['Amount payable'], errors='coerce')

    # Group by Name and Month
    monthly_earnings = df.groupby(['Name', 'Month'])['Amount payable'].sum().reset_index()
    monthly_earnings.columns = ['Name', 'Month', 'Monthly Amount']

    print(f"Total unique workers: {df['Name'].nunique()}", file=sys.stderr)
    print(f"Monthly earnings rows: {len(monthly_earnings)}", file=sys.stderr)

    # Find people who earned $25 or more
    serious_workers = monthly_earnings[monthly_earnings['Monthly Amount'] >= 25.0]
    serious_worker_names = serious_workers['Name'].unique()

    print(f"Serious workers found: {len(serious_worker_names)}", file=sys.stderr)

    if len(serious_worker_names) == 0:
        print("WARNING: No workers earning $25+ per month found!", file=sys.stderr)
        print(f"Max monthly earning: ${monthly_earnings['Monthly Amount'].max():.2f}", file=sys.stderr)
        print(f"Sample monthly earnings:", file=sys.stderr)
        print(monthly_earnings.nlargest(10, 'Monthly Amount')[['Name', 'Month', 'Monthly Amount']], file=sys.stderr)

    # Write results to file for inspection
    with open('debug_output.txt', 'w') as f:
        f.write(f"Total rows in CSV: {len(df)}\n")
        f.write(f"Unique workers: {df['Name'].nunique()}\n")
        f.write(f"Serious workers (≥$25/month): {len(serious_worker_names)}\n\n")
        f.write(f"Top 20 monthly earnings:\n")
        f.write(monthly_earnings.nlargest(20, 'Monthly Amount').to_string())
        f.write(f"\n\nColumn names: {list(df.columns)}\n")
        f.write(f"\nSample data:\n")
        f.write(df.head(10).to_string())

    print("Debug info written to debug_output.txt", file=sys.stderr)

    # Continue with report generation only if we have serious workers
    if len(serious_worker_names) > 0:
        # Get complete history
        serious_workers_history = monthly_earnings[monthly_earnings['Name'].isin(serious_worker_names)]

        # Calculate statistics
        worker_stats = []
        for name in serious_worker_names:
            worker_data = serious_workers_history[serious_workers_history['Name'] == name]
            all_worker_data = df[df['Name'] == name]

            stats = {
                'Name': name,
                'Email': all_worker_data['Personal Email'].iloc[0] if not all_worker_data.empty else '',
                'Country': all_worker_data['Country'].iloc[0] if not all_worker_data.empty else '',
                'Tier': all_worker_data['Tier'].iloc[0] if not all_worker_data.empty else '',
                'Months Worked': len(worker_data),
                'Total Earnings': worker_data['Monthly Amount'].sum(),
                'Average Monthly Earnings': worker_data['Monthly Amount'].mean(),
                'Max Monthly Earnings': worker_data['Monthly Amount'].max(),
                'Min Monthly Earnings': worker_data['Monthly Amount'].min(),
                'Months with $25+': len(worker_data[worker_data['Monthly Amount'] >= 25.0]),
                'Projects': ', '.join(all_worker_data['Project'].unique()),
                'Monthly Breakdown': worker_data.to_dict('records')
            }
            worker_stats.append(stats)

        # Sort by total earnings
        worker_stats_sorted = sorted(worker_stats, key=lambda x: x['Total Earnings'], reverse=True)

        print(f"Generated stats for {len(worker_stats_sorted)} workers", file=sys.stderr)

        # Generate HTML
        html_content = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Recurring Freelancers Analysis Report</title>
    <style>
        body {{
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            margin: 0;
            padding: 20px;
            background-color: #f5f5f5;
        }}
        .container {{
            max-width: 1400px;
            margin: 0 auto;
            background-color: white;
            padding: 30px;
            box-shadow: 0 0 10px rgba(0,0,0,0.1);
            border-radius: 8px;
        }}
        h1 {{
            color: #2c3e50;
            border-bottom: 3px solid #3498db;
            padding-bottom: 10px;
        }}
        h2 {{
            color: #34495e;
            margin-top: 30px;
        }}
        .summary {{
            background-color: #ecf0f1;
            padding: 20px;
            border-radius: 5px;
            margin: 20px 0;
        }}
        .summary-stats {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 15px;
            margin-top: 15px;
        }}
        .stat-box {{
            background-color: #3498db;
            color: white;
            padding: 15px;
            border-radius: 5px;
            text-align: center;
        }}
        .stat-box .number {{
            font-size: 32px;
            font-weight: bold;
        }}
        .stat-box .label {{
            font-size: 14px;
            margin-top: 5px;
        }}
        table {{
            width: 100%;
            border-collapse: collapse;
            margin: 20px 0;
        }}
        th {{
            background-color: #3498db;
            color: white;
            padding: 12px;
            text-align: left;
            font-weight: 600;
        }}
        td {{
            padding: 10px 12px;
            border-bottom: 1px solid #ddd;
        }}
        tr:hover {{
            background-color: #f8f9fa;
        }}
        .worker-card {{
            background-color: #fff;
            border: 1px solid #ddd;
            border-radius: 5px;
            padding: 20px;
            margin: 15px 0;
            box-shadow: 0 2px 4px rgba(0,0,0,0.05);
        }}
        .worker-header {{
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 15px;
            padding-bottom: 10px;
            border-bottom: 2px solid #3498db;
        }}
        .worker-name {{
            font-size: 20px;
            font-weight: bold;
            color: #2c3e50;
        }}
        .worker-total {{
            font-size: 24px;
            font-weight: bold;
            color: #27ae60;
        }}
        .worker-details {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
            gap: 10px;
            margin-bottom: 15px;
        }}
        .detail-item {{
            padding: 8px;
            background-color: #f8f9fa;
            border-radius: 3px;
        }}
        .detail-label {{
            font-weight: 600;
            color: #7f8c8d;
            font-size: 12px;
            text-transform: uppercase;
        }}
        .detail-value {{
            color: #2c3e50;
            font-size: 14px;
            margin-top: 3px;
        }}
        .monthly-table {{
            margin-top: 15px;
        }}
        .monthly-table table {{
            font-size: 14px;
        }}
        .highlight-month {{
            background-color: #d5f4e6;
            font-weight: bold;
        }}
        .badge {{
            display: inline-block;
            padding: 3px 8px;
            border-radius: 3px;
            font-size: 12px;
            font-weight: 600;
        }}
        .badge-success {{
            background-color: #27ae60;
            color: white;
        }}
        .badge-info {{
            background-color: #3498db;
            color: white;
        }}
        .projects-list {{
            font-size: 13px;
            color: #555;
            max-height: 100px;
            overflow-y: auto;
        }}
        .timestamp {{
            text-align: right;
            color: #7f8c8d;
            font-size: 12px;
            margin-top: 20px;
        }}
    </style>
</head>
<body>
    <div class="container">
        <h1>Recurring Freelancers Analysis Report</h1>
        <p><strong>Criteria:</strong> Freelancers earning $25 or more per month are considered serious workers worth training.</p>

        <div class="summary">
            <h2>Executive Summary</h2>
            <div class="summary-stats">
                <div class="stat-box">
                    <div class="number">{len(serious_worker_names)}</div>
                    <div class="label">Serious Freelancers</div>
                </div>
                <div class="stat-box">
                    <div class="number">${sum([w['Total Earnings'] for w in worker_stats_sorted]):,.2f}</div>
                    <div class="label">Total Paid</div>
                </div>
                <div class="stat-box">
                    <div class="number">${np.mean([w['Average Monthly Earnings'] for w in worker_stats_sorted]):,.2f}</div>
                    <div class="label">Avg Monthly Earnings</div>
                </div>
                <div class="stat-box">
                    <div class="number">{np.mean([w['Months Worked'] for w in worker_stats_sorted]):.1f}</div>
                    <div class="label">Avg Months Worked</div>
                </div>
            </div>
        </div>

        <h2>Top Performers Summary</h2>
        <table>
            <thead>
                <tr>
                    <th>#</th>
                    <th>Name</th>
                    <th>Country</th>
                    <th>Months Worked</th>
                    <th>Total Earnings</th>
                    <th>Avg Monthly</th>
                    <th>Max Monthly</th>
                    <th>Months with $25+</th>
                </tr>
            </thead>
            <tbody>
"""

        for idx, worker in enumerate(worker_stats_sorted, 1):
            html_content += f"""
                <tr>
                    <td>{idx}</td>
                    <td><strong>{worker['Name']}</strong></td>
                    <td>{worker['Country']}</td>
                    <td>{worker['Months Worked']}</td>
                    <td>${worker['Total Earnings']:,.2f}</td>
                    <td>${worker['Average Monthly Earnings']:,.2f}</td>
                    <td>${worker['Max Monthly Earnings']:,.2f}</td>
                    <td><span class="badge badge-success">{worker['Months with $25+']}</span></td>
                </tr>
"""

        html_content += """
            </tbody>
        </table>

        <h2>Detailed Individual Reports</h2>
        <p>Below are detailed breakdowns for each serious freelancer, showing month-by-month earnings.</p>
"""

        for idx, worker in enumerate(worker_stats_sorted, 1):
            html_content += f"""
        <div class="worker-card">
            <div class="worker-header">
                <div>
                    <div class="worker-name">{idx}. {worker['Name']}</div>
                    <div style="font-size: 14px; color: #7f8c8d; margin-top: 5px;">
                        {worker['Email']} | {worker['Country']} | <span class="badge badge-info">{worker['Tier']}</span>
                    </div>
                </div>
                <div class="worker-total">${worker['Total Earnings']:,.2f}</div>
            </div>

            <div class="worker-details">
                <div class="detail-item">
                    <div class="detail-label">Months Worked</div>
                    <div class="detail-value">{worker['Months Worked']}</div>
                </div>
                <div class="detail-item">
                    <div class="detail-label">Average Monthly</div>
                    <div class="detail-value">${worker['Average Monthly Earnings']:,.2f}</div>
                </div>
                <div class="detail-item">
                    <div class="detail-label">Max Monthly</div>
                    <div class="detail-value">${worker['Max Monthly Earnings']:,.2f}</div>
                </div>
                <div class="detail-item">
                    <div class="detail-label">Min Monthly</div>
                    <div class="detail-value">${worker['Min Monthly Earnings']:,.2f}</div>
                </div>
                <div class="detail-item">
                    <div class="detail-label">Months with $25+</div>
                    <div class="detail-value"><span class="badge badge-success">{worker['Months with $25+']}</span></div>
                </div>
            </div>

            <div class="detail-item">
                <div class="detail-label">Projects Worked On</div>
                <div class="detail-value projects-list">{worker['Projects']}</div>
            </div>

            <div class="monthly-table">
                <strong>Monthly Earnings Breakdown:</strong>
                <table>
                    <thead>
                        <tr>
                            <th>Month</th>
                            <th>Amount</th>
                        </tr>
                    </thead>
                    <tbody>
"""

            for month_data in worker['Monthly Breakdown']:
                highlight_class = 'highlight-month' if month_data['Monthly Amount'] >= 25 else ''
                html_content += f"""
                        <tr class="{highlight_class}">
                            <td>{month_data['Month']}</td>
                            <td>${month_data['Monthly Amount']:,.2f}</td>
                        </tr>
"""

            html_content += """
                    </tbody>
                </table>
            </div>
        </div>
"""

        html_content += f"""
        <div class="timestamp">
            Report generated on: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
        </div>
    </div>
</body>
</html>
"""

        with open('Freelancers_Analysis_Report.html', 'w', encoding='utf-8') as f:
            f.write(html_content)

        print(f"\n{'='*60}")
        print(f"Analysis Complete!")
        print(f"{'='*60}")
        print(f"Total serious freelancers (earning $25+ per month): {len(serious_worker_names)}")
        print(f"Report saved as: Freelancers_Analysis_Report.html")
        print(f"\nTop 10 Earners:")
        for idx, worker in enumerate(worker_stats_sorted[:10], 1):
            print(f"{idx}. {worker['Name']}: ${worker['Total Earnings']:,.2f} (Avg: ${worker['Average Monthly Earnings']:,.2f}/month)")
        print(f"{'='*60}\n")

except Exception as e:
    print(f"ERROR: {e}", file=sys.stderr)
    import traceback
    with open('error_log.txt', 'w') as f:
        f.write(f"Error: {e}\n\n")
        f.write(traceback.format_exc())
    raise
