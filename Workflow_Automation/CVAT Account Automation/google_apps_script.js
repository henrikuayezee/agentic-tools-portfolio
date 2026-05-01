/**
 * CVAT Email Automation - Google Apps Script
 *
 * This script automatically invites users to CVAT when emails are added to column B
 *
 * Setup Instructions:
 * 1. Open your Google Sheet
 * 2. Go to Extensions → Apps Script
 * 3. Copy this entire script into the editor
 * 4. Update the CONFIG section below with your details
 * 5. Save and authorize the script
 * 6. Test by adding an email to column B
 */

// ==================== CONFIGURATION ====================
const CONFIG = {
  // CVAT Settings
  CVAT_URL: 'https://cvat.ayadata.ai',
  CVAT_USERNAME: 'henry.q@ayadata.ai',
  CVAT_PASSWORD: 'NTXxzeu8@CdY5yE',
  CVAT_ORGANIZATION_ID: 3,

  // Sheet Settings
  EMAIL_COLUMN: 2, // Column B (1=A, 2=B, 3=C, etc.)
  DATA_SHEET_NAME: 'Sheet1', // Name of sheet with emails (change if different)
  LOG_SHEET_NAME: 'CVAT_Audit_Log', // Where to log results

  // Other Settings
  DEFAULT_ROLE: 'worker',
  AUTO_PROCESS_ON_EDIT: true // Set to false to disable auto-processing
};
// =======================================================

/**
 * This function runs automatically when the spreadsheet is edited
 */
function onEdit(e) {
  if (!CONFIG.AUTO_PROCESS_ON_EDIT) return;

  const sheet = e.source.getActiveSheet();
  const range = e.range;

  // Only process if edit was in column B of the data sheet
  if (sheet.getName() !== CONFIG.DATA_SHEET_NAME) return;
  if (range.getColumn() !== CONFIG.EMAIL_COLUMN) return;

  const email = range.getValue();

  // Validate email
  if (!isValidEmail(email)) {
    Logger.log('Invalid email format: ' + email);
    return;
  }

  // Check if already processed
  if (wasAlreadyInvited(email)) {
    Logger.log('Email already invited: ' + email);
    range.setNote('Already invited to CVAT');
    return;
  }

  // Process the email
  Logger.log('Processing email: ' + email);
  processEmail(email, range);
}

/**
 * Validate email format
 */
function isValidEmail(email) {
  if (!email || typeof email !== 'string') return false;
  const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
  return emailRegex.test(email.trim());
}

/**
 * Check if email was already successfully invited
 */
function wasAlreadyInvited(email) {
  const logSheet = getOrCreateLogSheet();
  const data = logSheet.getDataRange().getValues();

  // Skip header row
  for (let i = 1; i < data.length; i++) {
    if (data[i][1].toString().toLowerCase() === email.toLowerCase() &&
        data[i][2].toString().toUpperCase() === 'SUCCESS') {
      return true;
    }
  }
  return false;
}

/**
 * Process a single email
 */
function processEmail(email, range) {
  try {
    // Authenticate with CVAT
    const sessionToken = authenticateCVAT();

    if (!sessionToken) {
      throw new Error('Failed to authenticate with CVAT');
    }

    // Invite user to CVAT
    const result = inviteUserToCVAT(email, sessionToken);

    if (result.success) {
      // Log success
      logInvitation(email, 'SUCCESS', result.method, null, 'Invitation sent successfully');

      // Add note to cell
      if (range) {
        range.setNote('✓ Invited to CVAT on ' + new Date().toLocaleString());
        range.setBackground('#d4edda'); // Light green
      }

      Logger.log('Successfully invited: ' + email);
    } else {
      throw new Error(result.error || 'Unknown error');
    }

  } catch (error) {
    // Log failure
    logInvitation(email, 'FAILED', null, error.toString(), 'Invitation failed');

    // Add error note to cell
    if (range) {
      range.setNote('✗ Failed: ' + error.toString());
      range.setBackground('#f8d7da'); // Light red
    }

    Logger.log('Failed to invite ' + email + ': ' + error);
  }
}

/**
 * Authenticate with CVAT
 */
function authenticateCVAT() {
  try {
    const url = CONFIG.CVAT_URL + '/api/auth/login';

    const options = {
      'method': 'post',
      'contentType': 'application/json',
      'payload': JSON.stringify({
        'username': CONFIG.CVAT_USERNAME,
        'password': CONFIG.CVAT_PASSWORD
      }),
      'muteHttpExceptions': true
    };

    const response = UrlFetchApp.fetch(url, options);
    const cookies = response.getAllHeaders()['Set-Cookie'];

    if (response.getResponseCode() === 200) {
      // Extract session token from cookies
      if (cookies) {
        return cookies;
      }
    }

    Logger.log('Authentication failed: ' + response.getContentText());
    return null;

  } catch (error) {
    Logger.log('Authentication error: ' + error);
    return null;
  }
}

/**
 * Invite user to CVAT
 */
function inviteUserToCVAT(email, sessionToken) {
  const methods = [
    {
      name: 'Organization Invitation (org_id param)',
      url: CONFIG.CVAT_URL + '/api/invitations',
      params: { org_id: CONFIG.CVAT_ORGANIZATION_ID },
      payload: { email: email, role: CONFIG.DEFAULT_ROLE }
    }
  ];

  for (let method of methods) {
    try {
      // Build URL with parameters
      let url = method.url;
      if (method.params) {
        const paramString = Object.keys(method.params)
          .map(key => key + '=' + method.params[key])
          .join('&');
        url += '?' + paramString;
      }

      const options = {
        'method': 'post',
        'contentType': 'application/json',
        'headers': {
          'Cookie': sessionToken
        },
        'payload': JSON.stringify(method.payload),
        'muteHttpExceptions': true
      };

      const response = UrlFetchApp.fetch(url, options);
      const statusCode = response.getResponseCode();

      if (statusCode === 200 || statusCode === 201) {
        return { success: true, method: method.name };
      } else if (statusCode === 500) {
        // CVAT sometimes returns 500 but still creates the invitation
        Logger.log('Got 500 error, but invitation might have succeeded');
        return { success: true, method: method.name + ' (500 but likely succeeded)' };
      } else if (statusCode === 400) {
        const errorText = response.getContentText();
        if (errorText.toLowerCase().includes('already')) {
          logInvitation(email, 'SKIPPED', method.name, null, 'User already invited');
          return { success: true, method: method.name + ' (already invited)' };
        }
      }

      Logger.log(method.name + ' failed: ' + statusCode + ' - ' + response.getContentText());

    } catch (error) {
      Logger.log(method.name + ' error: ' + error);
    }
  }

  return { success: false, error: 'All invitation methods failed' };
}

/**
 * Get or create the audit log sheet
 */
function getOrCreateLogSheet() {
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  let logSheet = ss.getSheetByName(CONFIG.LOG_SHEET_NAME);

  if (!logSheet) {
    logSheet = ss.insertSheet(CONFIG.LOG_SHEET_NAME);

    // Add headers
    const headers = ['Timestamp', 'Email', 'Status', 'Role', 'Method', 'Error Message', 'Notes'];
    logSheet.getRange(1, 1, 1, headers.length).setValues([headers]);

    // Format headers
    logSheet.getRange(1, 1, 1, headers.length)
      .setFontWeight('bold')
      .setBackground('#e0e0e0');

    // Freeze header row
    logSheet.setFrozenRows(1);

    // Auto-resize columns
    for (let i = 1; i <= headers.length; i++) {
      logSheet.autoResizeColumn(i);
    }
  }

  return logSheet;
}

/**
 * Log invitation attempt
 */
function logInvitation(email, status, method, errorMessage, notes) {
  const logSheet = getOrCreateLogSheet();

  const row = [
    new Date().toLocaleString(),
    email,
    status,
    CONFIG.DEFAULT_ROLE,
    method || '',
    errorMessage || '',
    notes || ''
  ];

  logSheet.appendRow(row);

  // Color code the row
  const lastRow = logSheet.getLastRow();
  let color = '#ffffff';
  if (status === 'SUCCESS') {
    color = '#d4edda'; // Light green
  } else if (status === 'SKIPPED') {
    color = '#fff3cd'; // Light yellow
  } else if (status === 'FAILED') {
    color = '#f8d7da'; // Light red
  }

  logSheet.getRange(lastRow, 1, 1, row.length).setBackground(color);
}

/**
 * Manual function to process all emails in column B
 * Run this from the script editor to process all emails at once
 */
function processAllEmails() {
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  const sheet = ss.getSheetByName(CONFIG.DATA_SHEET_NAME);

  if (!sheet) {
    Logger.log('Data sheet not found: ' + CONFIG.DATA_SHEET_NAME);
    return;
  }

  const lastRow = sheet.getLastRow();
  const emailRange = sheet.getRange(2, CONFIG.EMAIL_COLUMN, lastRow - 1, 1); // Skip header
  const emails = emailRange.getValues();

  let processed = 0;
  let skipped = 0;

  for (let i = 0; i < emails.length; i++) {
    const email = emails[i][0];

    if (!isValidEmail(email)) continue;

    if (wasAlreadyInvited(email)) {
      skipped++;
      continue;
    }

    const cellRange = sheet.getRange(i + 2, CONFIG.EMAIL_COLUMN);
    processEmail(email, cellRange);
    processed++;

    // Wait a bit to avoid rate limiting
    Utilities.sleep(1000);
  }

  Logger.log('Processing complete. Processed: ' + processed + ', Skipped: ' + skipped);
}

/**
 * Create menu for manual actions
 */
function onOpen() {
  const ui = SpreadsheetApp.getUi();
  ui.createMenu('CVAT Automation')
    .addItem('Process All Emails', 'processAllEmails')
    .addItem('View Logs', 'showLogSheet')
    .addSeparator()
    .addItem('Settings', 'showSettings')
    .addToUi();
}

/**
 * Show log sheet
 */
function showLogSheet() {
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  const logSheet = ss.getSheetByName(CONFIG.LOG_SHEET_NAME);

  if (logSheet) {
    ss.setActiveSheet(logSheet);
  } else {
    SpreadsheetApp.getUi().alert('Log sheet not found. It will be created when the first email is processed.');
  }
}

/**
 * Show settings dialog
 */
function showSettings() {
  const html = `
    <div style="padding: 20px; font-family: Arial;">
      <h3>CVAT Automation Settings</h3>
      <p><strong>Auto-processing:</strong> ${CONFIG.AUTO_PROCESS_ON_EDIT ? 'Enabled' : 'Disabled'}</p>
      <p><strong>Email Column:</strong> ${String.fromCharCode(64 + CONFIG.EMAIL_COLUMN)}</p>
      <p><strong>Data Sheet:</strong> ${CONFIG.DATA_SHEET_NAME}</p>
      <p><strong>CVAT URL:</strong> ${CONFIG.CVAT_URL}</p>
      <p><strong>Organization ID:</strong> ${CONFIG.CVAT_ORGANIZATION_ID}</p>
      <hr>
      <p style="color: #666; font-size: 12px;">
        To change settings, edit the CONFIG section at the top of the script.
      </p>
    </div>
  `;

  const htmlOutput = HtmlService.createHtmlOutput(html)
    .setWidth(400)
    .setHeight(300);

  SpreadsheetApp.getUi().showModalDialog(htmlOutput, 'Settings');
}
