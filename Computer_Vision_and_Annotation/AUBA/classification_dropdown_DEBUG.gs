/**
 * Apps Script for Classification and Subtype Dependent Dropdowns - DEBUG VERSION
 *
 * SETUP INSTRUCTIONS:
 * 1. Open your Google Sheet
 * 2. Go to Extensions > Apps Script
 * 3. Copy and paste this entire code
 * 4. Update the SHEETS_CONFIG section below with your actual sheet names and column letters
 * 5. Save and run the setupDropdowns() function once
 * 6. Run applySubtypeDropdownsToExistingData() to apply dropdowns to pre-existing data
 * 7. The onEdit() function will run automatically when you edit cells
 */

// ==================== CONFIGURATION ====================
// Add all sheets you want to apply dropdowns to
const SHEETS_CONFIG = [
  {
    SHEET_NAME: 'main_worksheet',  // Change to your actual sheet name
    FILE_TYPE_COLUMN: 'C',  // Column letter for File Type dropdown
    FILE_SUBTYPE_COLUMN: 'D',  // Column letter for File Subtype dropdown
    FIRST_DATA_ROW: 2,  // First row where data starts (usually 2 if row 1 is headers)
    LAST_DATA_ROW: 2786  // Maximum row to apply validation (adjust as needed)
  }
];

// ==================== CLASSIFICATION DATA ====================
const CLASSIFICATION_DATA = {
  "Bill of Lading / Waybills": [
    '{"modeOfTransport": "ocean", "country": "Other"}',
    '{"modeOfTransport": "ground", "country": "MX"}',
    '{"modeOfTransport": "ground", "country": "Other"}',
    '{"modeOfTransport": "ground", "country": "GT"}',
    '{"modeOfTransport": "air", "country": "Other", "airWaybillSubtype": "iata"}',
    '{"modeOfTransport": "air", "country": "Other", "airWaybillSubtype": "other"}'
  ],
  "Certificate of Origin": [
    '{"certificateOfOriginType": "China"}',
    '{"certificateOfOriginType": "ChinaChileFTA"}',
    '{"certificateOfOriginType": "USMCA"}',
    '{"certificateOfOriginType": "NAFTA"}',
    '{"certificateOfOriginType": "Other"}'
  ],
  "Commercial Invoice": [
    '{"commercialInvoiceSubtype": "goods"}',
    '{"commercialInvoiceSubtype": "logistics"}',
    '{"commercialInvoiceSubtype": "customs"}',
    '{"commercialInvoiceSubtype": "other"}'
  ],
  "Customs Document": [
    '{"customsDocumentSubtype": "Mexican Pedimento"}',
    '{"customsDocumentSubtype": "Simplified Mexican Pedimento"}',
    '{"customsDocumentSubtype": "DODA"}'
  ],
  "Packing List": [
    '{"modeOfTransport": "ocean"}',
    '{"modeOfTransport": "ground"}',
    '{"modeOfTransport": "air"}',
    '{"modeOfTransport": "other"}'
  ],
  "Proforma Invoice": [],
  "Purchase Order": [],
  "Arrival Notice": [],
  "Advice of Shipment": [],
  "Payment Receipts": [],
  "Labels": [],
  "Technical Specifications": [],
  "Other": [],
  "Unsure": []
};

// ==================== MAIN FUNCTIONS ====================

/**
 * Run this function once to set up the File Type dropdown for all configured sheets
 * It will add data validation to the File Type column
 */
function setupDropdowns() {
  const spreadsheet = SpreadsheetApp.getActiveSpreadsheet();
  const fileTypes = Object.keys(CLASSIFICATION_DATA);
  const fileTypeRule = SpreadsheetApp.newDataValidation()
    .requireValueInList(fileTypes, true)
    .setAllowInvalid(false)
    .build();

  let successCount = 0;
  let missingSheets = [];

  // Loop through all configured sheets
  SHEETS_CONFIG.forEach(config => {
    const sheet = spreadsheet.getSheetByName(config.SHEET_NAME);

    if (!sheet) {
      missingSheets.push(config.SHEET_NAME);
      return;
    }

    // Apply to File Type column
    const fileTypeRange = sheet.getRange(
      config.FILE_TYPE_COLUMN + config.FIRST_DATA_ROW + ':' +
      config.FILE_TYPE_COLUMN + config.LAST_DATA_ROW
    );
    fileTypeRange.setDataValidation(fileTypeRule);
    successCount++;
  });

  // Show result message
  let message = `Dropdown setup complete!\n${successCount} sheet(s) configured.`;
  if (missingSheets.length > 0) {
    message += `\n\nWarning: These sheets were not found:\n${missingSheets.join(', ')}`;
  }
  SpreadsheetApp.getUi().alert(message);
}

/**
 * Run this function to apply subtype dropdowns to ALL existing rows based on their current File Type
 * This is useful when you have pre-existing data
 */
function applySubtypeDropdownsToExistingData() {
  const spreadsheet = SpreadsheetApp.getActiveSpreadsheet();
  let totalProcessed = 0;

  SHEETS_CONFIG.forEach(config => {
    const sheet = spreadsheet.getSheetByName(config.SHEET_NAME);
    if (!sheet) return;

    const fileTypeColNumber = columnLetterToNumber(config.FILE_TYPE_COLUMN);
    const subtypeColNumber = columnLetterToNumber(config.FILE_SUBTYPE_COLUMN);

    // Get all File Type values in the range
    const fileTypeRange = sheet.getRange(config.FIRST_DATA_ROW, fileTypeColNumber, config.LAST_DATA_ROW - config.FIRST_DATA_ROW + 1);
    const fileTypeValues = fileTypeRange.getValues();

    // Process each row
    fileTypeValues.forEach((row, index) => {
      const fileType = row[0];
      const actualRow = config.FIRST_DATA_ROW + index;

      // Skip if no file type selected
      if (!fileType || fileType === '') return;

      // Get the subtype cell
      const subtypeCell = sheet.getRange(actualRow, subtypeColNumber);

      // Clear existing validation
      subtypeCell.clearDataValidations();

      // If file type has subtypes, apply dropdown
      if (CLASSIFICATION_DATA[fileType] && CLASSIFICATION_DATA[fileType].length > 0) {
        const subtypes = CLASSIFICATION_DATA[fileType];
        const subtypeRule = SpreadsheetApp.newDataValidation()
          .requireValueInList(subtypes, true)
          .setAllowInvalid(false)
          .build();

        subtypeCell.setDataValidation(subtypeRule);
        totalProcessed++;
      }
    });
  });

  SpreadsheetApp.getUi().alert(`Applied subtype dropdowns to ${totalProcessed} existing row(s)!`);
}

/**
 * DEBUG: Test the onEdit function manually
 * Run this to see what's happening when you edit a cell
 */
function testOnEdit() {
  const sheet = SpreadsheetApp.getActiveSpreadsheet().getActiveSheet();
  const sheetName = sheet.getName();

  SpreadsheetApp.getUi().alert(
    'Debug Info:\n\n' +
    'Current Sheet Name: "' + sheetName + '"\n' +
    'Expected Sheet Name: "' + SHEETS_CONFIG[0].SHEET_NAME + '"\n' +
    'Names Match: ' + (sheetName === SHEETS_CONFIG[0].SHEET_NAME)
  );
}

/**
 * This function runs automatically when a cell is edited
 * It updates the File Subtype dropdown based on the selected File Type
 */
function onEdit(e) {
  try {
    const sheet = e.source.getActiveSheet();
    const range = e.range;
    const sheetName = sheet.getName();

    // Find the config for this sheet
    const config = SHEETS_CONFIG.find(c => c.SHEET_NAME === sheetName);

    // If this sheet is not in our config, exit
    if (!config) {
      Logger.log('Sheet not found in config: ' + sheetName);
      return;
    }

    // Only run when File Type column is edited
    const editedColumn = range.getColumn();
    const fileTypeColNumber = columnLetterToNumber(config.FILE_TYPE_COLUMN);

    if (editedColumn !== fileTypeColNumber) {
      Logger.log('Wrong column edited. Expected: ' + fileTypeColNumber + ', Got: ' + editedColumn);
      return;
    }

    // Get the edited row
    const row = range.getRow();

    // Only apply to data rows
    if (row < config.FIRST_DATA_ROW) {
      Logger.log('Row is before first data row: ' + row);
      return;
    }

    // Get the selected file type
    const fileType = range.getValue();
    Logger.log('File Type selected: ' + fileType);

    // Get the corresponding subtype cell
    const subtypeCell = sheet.getRange(config.FILE_SUBTYPE_COLUMN + row);

    // Clear existing subtype value
    subtypeCell.clearContent();
    subtypeCell.clearDataValidations();

    // If file type exists in our data
    if (CLASSIFICATION_DATA[fileType]) {
      const subtypes = CLASSIFICATION_DATA[fileType];
      Logger.log('Found ' + subtypes.length + ' subtypes');

      // If there are subtypes, create dropdown
      if (subtypes.length > 0) {
        const subtypeRule = SpreadsheetApp.newDataValidation()
          .requireValueInList(subtypes, true)
          .setAllowInvalid(false)
          .build();

        subtypeCell.setDataValidation(subtypeRule);
        Logger.log('Dropdown applied successfully');
      }
    } else {
      Logger.log('File type not found in CLASSIFICATION_DATA: ' + fileType);
    }
  } catch (error) {
    Logger.log('Error in onEdit: ' + error.toString());
  }
}

/**
 * Helper function to convert column letter to number
 * A = 1, B = 2, C = 3, etc.
 */
function columnLetterToNumber(letter) {
  let column = 0;
  const length = letter.length;
  for (let i = 0; i < length; i++) {
    column += (letter.charCodeAt(i) - 64) * Math.pow(26, length - i - 1);
  }
  return column;
}

/**
 * Optional: Clear all dropdowns and validations for all configured sheets
 */
function clearAllDropdowns() {
  const spreadsheet = SpreadsheetApp.getActiveSpreadsheet();
  let clearedCount = 0;

  SHEETS_CONFIG.forEach(config => {
    const sheet = spreadsheet.getSheetByName(config.SHEET_NAME);

    if (!sheet) return;

    const fileTypeRange = sheet.getRange(
      config.FILE_TYPE_COLUMN + config.FIRST_DATA_ROW + ':' +
      config.FILE_TYPE_COLUMN + config.LAST_DATA_ROW
    );

    const subtypeRange = sheet.getRange(
      config.FILE_SUBTYPE_COLUMN + config.FIRST_DATA_ROW + ':' +
      config.FILE_SUBTYPE_COLUMN + config.LAST_DATA_ROW
    );

    fileTypeRange.clearDataValidations();
    subtypeRange.clearDataValidations();
    clearedCount++;
  });

  SpreadsheetApp.getUi().alert(`Dropdowns cleared from ${clearedCount} sheet(s)!`);
}
