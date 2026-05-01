/**
 * Google Apps Script to generate Fi Daily Stats
 * 
 * Instructions:
 * 1. Open your Google Sheet.
 * 2. Go to Extensions > Apps Script.
 * 3. Paste this code into the script editor.
 * 4. Save and refresh your spreadsheet.
 * 5. You will see a new menu "Fi Stats" > "Generate Stats".
 */

// CONFIGURATION
const SHEET_NAMES = {
    SESSION: 'session',
    STAGE: 'stage',
    OUTPUT: 'stats from Fi'
};

// Toggle this to true to CLEAR the output sheet before writing, false to APPEND
const CLEAR_OUTPUT_BEFORE_WRITE = true;

function onOpen() {
    const ui = SpreadsheetApp.getUi();
    ui.createMenu('Fi Stats')
        .addItem('Generate Stats', 'openDateDialog')
        .addToUi();
}

/**
 * Opens a modal dialog with a calendar picker.
 */
function openDateDialog() {
    const html = HtmlService.createHtmlOutput(`
    <!DOCTYPE html>
    <html>
      <head>
        <base target="_top">
        <style>
          body { font-family: sans-serif; padding: 20px; color: #333; }
          .form-group { margin-bottom: 20px; }
          label { display: block; margin-bottom: 8px; font-weight: bold; }
          input[type="date"] { 
            width: 100%; 
            padding: 10px; 
            box-sizing: border-box; 
            border: 1px solid #ccc; 
            border-radius: 4px;
            font-size: 14px;
          }
          button { 
            background-color: #4285f4; 
            color: white; 
            border: none; 
            padding: 12px 24px; 
            border-radius: 4px; 
            cursor: pointer; 
            font-size: 14px;
            width: 100%;
          }
          button:hover { background-color: #357abd; }
          .note { font-size: 12px; color: #666; margin-top: 5px; }
        </style>
      </head>
      <body>
        <div class="form-group">
          <label for="startDate">Start Date</label>
          <input type="date" id="startDate" name="startDate">
        </div>
        <div class="form-group">
          <label for="endDate">End Date (Optional)</label>
          <input type="date" id="endDate" name="endDate">
          <div class="note">Leave empty for single day</div>
        </div>
        <button id="btn" onclick="submitForm()">Generate Stats</button>
        
        <script>
          function submitForm() {
            var start = document.getElementById('startDate').value;
            var end = document.getElementById('endDate').value;
            
            if (!start) {
              alert('Please select a start date.');
              return;
            }
            
            // Disable button
            var btn = document.getElementById('btn');
            btn.disabled = true;
            btn.innerText = 'Processing...';
            
            var input = start;
            if (end) {
              input += ':' + end;
            }
            
            google.script.run
              .withSuccessHandler(function() { 
                google.script.host.close(); 
              })
              .withFailureHandler(function(err) { 
                alert('Error: ' + err); 
                btn.disabled = false;
                btn.innerText = 'Generate Stats';
              })
              .generateStats(input);
          }
        </script>
      </body>
    </html>
  `)
        .setWidth(350)
        .setHeight(350);

    SpreadsheetApp.getUi().showModalDialog(html, 'Select Date Range');
}

/**
 * Main function to generate stats.
 */
function generateStats(dateInput) {
    const ss = SpreadsheetApp.getActiveSpreadsheet();

    ss.toast('Generating stats...', 'Fi Stats', 5);

    const sessionSheet = getSheetIgnoringCase(ss, SHEET_NAMES.SESSION);
    const stageSheet = getSheetIgnoringCase(ss, SHEET_NAMES.STAGE);
    let outputSheet = getSheetIgnoringCase(ss, SHEET_NAMES.OUTPUT);

    if (!sessionSheet || !stageSheet) {
        throw new Error(`Could not find sheets. Looked for "${SHEET_NAMES.SESSION}" and "${SHEET_NAMES.STAGE}" (case-insensitive).`);
    }

    if (!outputSheet) {
        outputSheet = ss.insertSheet(SHEET_NAMES.OUTPUT);
    }

    // Parse Date Range
    const dates = parseDateInput(dateInput);

    // Read Data
    // Session: Fill Email, DO NOT Fill Date (matches Python logic)
    const date = row['Date'];

    // Strict date matching
    if (!dates.includes(date)) return;

    const step = row['Step'];
    const countDistinct = parseNumber(row['CountDistinct of Item Id']);
    const avgDuration = parseNumber(row['Avg Duration Mins per Item']);
    const avgAction = parseNumber(row['Avg Action Count per Item']);

    const hours = (countDistinct * avgDuration) / 60;

    let stageStepName = step;
    if (step === 'ANNOTATE') stageStepName = 'ANNOTATION';

    const lookupKey = `${email}|${date}|${stageStepName}`;
    const falseCount = stageLookup[lookupKey] || 0;

    // Format numbers to 2 decimal places for consistency
    results.push([
        email,
        date,
        step,
        countDistinct,
        Number(avgDuration.toFixed(2)),
        Number(avgAction.toFixed(2)),
        Number(hours.toFixed(2)),
        falseCount
    ]);
});

// Write to Output
if (CLEAR_OUTPUT_BEFORE_WRITE) {
    outputSheet.clear();
    outputSheet.appendRow(header);
} else {
    if (outputSheet.getLastRow() === 0) {
        outputSheet.appendRow(header);
    }
}

if (results.length > 0) {
    outputSheet.getRange(outputSheet.getLastRow() + 1, 1, results.length, results[0].length).setValues(results);
}

ss.toast('Stats generated successfully!', 'Fi Stats', 5);
}

// --- HELPER FUNCTIONS ---

function getSheetIgnoringCase(ss, sheetName) {
    const sheets = ss.getSheets();
    const target = sheetName.toLowerCase();
    for (let i = 0; i < sheets.length; i++) {
        if (sheets[i].getName().toLowerCase() === target) {
            return sheets[i];
        }
    }
    return null;
}

/**
 * Reads sheet data, finds the correct header row (starting with 'Email').
 * 
 * @param {Sheet} sheet - The sheet to read.
 * @param {boolean} fillDate - If true, fills down the Date column. If false, leaves empty dates as empty.
 */
function getSheetDataWithFillDown(sheet, fillDate) {
    const data = sheet.getDataRange().getDisplayValues();

    // Find the header row index
    let headerIndex = -1;
    for (let i = 0; i < data.length; i++) {
        // Look for 'Email' in the first column (case insensitive)
        if (data[i][0] && data[i][0].toString().toLowerCase().trim() === 'email') {
            headerIndex = i;
            break;
        }
    }

    if (headerIndex === -1) {
        headerIndex = 0;
    }

    const headers = data[headerIndex];
    const rows = data.slice(headerIndex + 1);

    const processedData = [];
    let lastEmail = '';
    let lastDate = '';

    rows.forEach(row => {
        // Fill down Email (Column 0)
        if (row[0] && row[0].trim() !== '') {
            lastEmail = row[0].trim();
        }

        // Handle Date (Column 1)
        let currentDate = '';
        if (row[1] && row[1].trim() !== '') {
            currentDate = formatDate(row[1].trim());
            lastDate = currentDate;
        } else {
            // If empty, use lastDate ONLY if fillDate is true
            if (fillDate) {
                currentDate = lastDate;
            }
        }

        const email = lastEmail;
        const date = currentDate;

        if (!email) return;

        const rowObj = {};
        rowObj['Email'] = email;
        rowObj['Date'] = date;

        headers.forEach((header, index) => {
            const key = header ? header.trim() : '';
            if (!key) return;
            rowObj[key] = row[index];
        });

        processedData.push(rowObj);
    });

    return processedData;
}

function buildStageLookup(stageData) {
    const lookup = {};

    stageData.forEach(row => {
        // Find header for status (e.g., "Next If Accepted")
        const statusKey = Object.keys(row).find(k => k.toLowerCase().includes('next if') || k.toLowerCase().includes('stage'));
        if (!statusKey) return;

        const status = row[statusKey].toString().toLowerCase();

        if (status === 'false') {
            const email = row['Email'];
            const date = row['Date'];

            ['ANNOTATION', 'PRESCREEN', 'REVIEW'].forEach(stepName => {
                const headerKey = Object.keys(row).find(k => k.toUpperCase() === stepName);
                if (headerKey) {
                    const count = parseNumber(row[headerKey]);
                    if (count > 0) {
                        const key = `${email}|${date}|${stepName}`;
                        lookup[key] = count;
                    }
                }
            });
        }
    });

    return lookup;
}

function parseDateInput(input) {
    const dates = [];
    if (input.includes(':')) {
        const parts = input.split(':');
        const start = new Date(parts[0]);
        const end = new Date(parts[1]);

        if (start > end) return dates;

        for (let d = new Date(start); d <= end; d.setDate(d.getDate() + 1)) {
            dates.push(formatDate(d));
        }
    } else {
        dates.push(input);
    }
    return dates;
}

function parseNumber(str) {
    if (!str) return 0;
    if (typeof str === 'number') return str;
    return parseFloat(str.replace(/,/g, '')) || 0;
}

function formatDate(dateInput) {
    if (!dateInput) return '';
    if (typeof dateInput === 'string' && /^\d{4}-\d{2}-\d{2}$/.test(dateInput)) {
        return dateInput;
    }
    const d = new Date(dateInput);
    if (isNaN(d.getTime())) return '';

    const year = d.getFullYear();
    const month = ('0' + (d.getMonth() + 1)).slice(-2);
    const day = ('0' + d.getDate()).slice(-2);
    return `${year}-${month}-${day}`;
}
