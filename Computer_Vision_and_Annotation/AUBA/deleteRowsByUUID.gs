/**
 * Apps Script to Delete Rows by File UUID
 *
 * SETUP INSTRUCTIONS:
 * 1. Open your Google Sheet
 * 2. Go to Extensions > Apps Script
 * 3. Copy and paste this code
 * 4. Update the CONFIG section below
 * 5. Update the UUID_LIST array with the UUIDs you want to delete
 * 6. Run deleteRowsByUUID() function
 */

// ==================== CONFIGURATION ====================
const DELETE_CONFIG = {
  SHEET_NAME: 'Sheet12',  // Change to your actual sheet name
  UUID_COLUMN: 'A',  // Column letter where File UUIDs are located
  FIRST_DATA_ROW: 2  // First row where data starts (usually 2 if row 1 is headers)
};

// ==================== UUID LIST TO DELETE ====================
const UUID_LIST = [
  '0166cf84-d1f9-40b6-82c5-e99542afdd20',
  '0179483a-85ca-4582-bfab-2d6fde004ab9',
  '017a7ab0-fade-4845-bde6-4c0750d6647e',
  '018d79e3-3e5d-4971-a7fd-f312bce10b85',
  '01aeb938-4246-4d84-b190-21c758706298',
  '01c93565-6027-475b-bc61-67b1cb5b4f8a',
  '024a68df-70e6-47dc-8877-7bf9d77d07c4',
  '02847b0e-d039-4912-8e1a-ddeb10ffbf1b',
  '02ad5efb-de05-41bb-a125-a09ca125efb2',
  '02af9290-4237-46ce-8fe0-9437f8e09c1e',
  '03f4f5c2-2b54-4197-aabf-f76bd53151cd',
  '03ffee4e-4f94-47cb-83a4-6e55faf40712',
  '046f4db6-de59-4fe7-9178-c08130ab3138',
  '04d5acd0-95eb-4c71-99e3-88348e1b79b0',
  '05271aba-7d49-458e-bd9b-12ac56b9c4a7',
  '0541f94f-51bf-4751-96f8-45215e3ff989',
  '0565f986-3527-4dc4-a589-1846bd901e4a',
  '0589a8f1-312b-425d-98ba-a92932df9ab1',
  '059b502c-4184-435c-9d7d-7c75edeafe18',
  '05a531a6-9307-4983-af1f-6fb146d879ba',
  '05f27d0f-49fc-46f7-8201-5ec09fed615d',
  '064c1830-09a3-4ae3-bd7e-5f92afb1c6c7',
  '06838e61-1bc5-4e56-b4f5-b50ae156c5ad',
  '06c3b228-bdef-4b5e-b9ac-6358439fa2c6',
  '071995ea-0c7c-4cfb-a8e9-f3366da3c226',
  '075c6287-4345-4f65-820e-cc3b1518ae49',
  '07a5aae7-c3fb-4a74-810e-4045a85a13ec',
  '07e4ca9b-98d7-41a0-a9b6-679aa9c25a95',
  '07edb60d-88e4-4b4b-b2ac-01bcf71a00fd',
  '0828c02b-4837-4201-b294-bd21425044e1',
  '082dfff7-3f41-4983-9483-69375552ad04',
  '0875e510-4a43-4041-b319-0d0c88327808',
  '08c40054-4758-4109-9a7b-f90bbb66c42d',
  '08fa58e2-a1c7-4f5a-80a1-810cf4c62363',
  '09629800-3229-4f51-b5bc-dc378d86cd59',
  '096961be-9f2e-4a9f-8421-e20cd8b43c17',
  '097e4c41-bfd5-490c-9858-b7c292a369f2',
  '097ee14f-3de4-4cf6-b191-de565d9acac5',
  '098ce514-af7e-4a09-9f45-0163dec598db',
  '09cd3b45-de42-4083-bbe4-ec2e74781d80',
  '09f968ee-af64-4f9e-b6ef-a1dd0d20f725',
  '0a09b3f8-46fc-476a-b7be-b1344f56e56c',
  '0a2479bc-a4c8-402b-904f-0e54aa1cc506',
  '0a6dd367-2f3d-4edc-9497-cd39ad20b710',
  '0a80241a-d09e-40e1-9aad-17e826abeb41',
  '0a85d173-7984-430e-b41b-fbe54c029dba',
  '0a98ca88-2244-49ca-bb19-c32090d0193d',
  '0ace2278-35c9-477a-8a5c-0e97b64f46d7',
  '0b54f161-a5dc-4676-9f65-2ad72bba4cd0',
  '0b8f3302-f0bd-4d2c-9c9e-a551911ef2f0',
  '0c0ddaec-2084-4588-8eaf-4f30bacc6dc5',
  '0c14ba8a-beb8-40e9-98fc-e97091122127',
  '0c217015-2454-4dd9-9703-b93f234fed56',
  '0c3f1e3e-86a7-474b-a5eb-616cb1f62157',
  '0c477a2b-88bf-46c4-9418-c8c19f4e6625',
  '0c7d435f-570d-4a66-b5db-b5bd41265f7e',
  '0c8b7ae9-cc35-46e9-854b-7ca00cfab1a4',
  '0cbc83ad-6868-492c-a151-b31960b9ee3f',
  '0cd0653e-0f12-4a67-8970-b9ba74072924',
  '0cdcb1c8-8467-4769-9296-c7ea4f95ded5',
  '0ceba424-0072-4162-b21e-3a125544bf0a',
  '15b550fb-e0cc-4895-afe4-d1f03e82d6a4',
  '15e26831-f087-4087-8c4e-aba240ec5c4c',
  '16725627-9030-4d6f-979e-1551a93ce521',
  '1679d9b8-04f0-4570-be7f-ef6aaf7397e5',
  '167f87ea-326e-4a7f-9cbd-d4996fd6709c',
  '168101cc-5c18-4f14-867b-40488d82a2e5',
  '16b7bd5a-b156-42e4-b900-8dc8a20c75e7',
  '175cd043-1ef9-4543-8d6d-ed1b2fd87e52',
  '17726e76-970b-4556-91fe-838873e9af89',
  '17a8713d-4752-48d0-bc38-e60c514a8eea',
  '17e64d5b-b423-49c5-8177-196538213327',
  '17e8c3f8-2f54-4e1d-9f71-f42b28a2b413',
  '17fae11e-2a68-42e9-8da4-f95c6c6ff50e',
  '18190299-2c15-42f1-b640-41e3afa804a8',
  '1866ca61-0eeb-4357-9a85-f4ded263e62f',
  '1885f6ec-8c2a-4726-b30a-f2c99f1eb5e5',
  '189fb90c-7fb5-4425-9395-cd60b930b8df',
  '18e9297d-25cf-4f81-a21b-338a7724437a',
  '18fbb87b-8418-4f76-aca7-99517ce61192',
  '19d9cf8d-0fd0-4ffb-8940-5be51f36ad8c',
  '1a6c6ff3-5dab-4da4-96b4-796b285ae37e',
  '1add392c-2e42-4e9e-948b-2a036403c684',
  '1b1c6afd-c0c8-447b-84a7-ecec3f18a567',
  '1b1f0d18-894f-4c0a-8a06-8d5802e0f426',
  '1b48a917-afae-47e7-aeff-b27db7d39994',
  '1b4a4848-c7d3-40bb-9a50-d37536070bf9',
  '1b8709dc-ddd1-436c-9f31-fb4446b9adb0',
  '1b878202-10d1-4804-80dd-789e99054fb4',
  '1baa1f60-1222-41ea-abe0-435f301f683f',
  '1bbd9e37-64f4-46c9-a690-254e043cada7',
  '1c0ab3e1-a420-4d4e-824a-9c4ee9b9367a',
  '1c114ba2-febb-4958-a842-df7cd9eb2786',
  '1c681f99-d952-4a7a-b28f-e6ebb95173a2',
  '1c806add-81d4-4696-a040-6046b5150928',
  '1c951c20-8b02-4eda-8072-53bc160c80c5',
  '1cfb6a5e-9512-41a2-b7e8-3d769358c59d',
  '1d5ca587-40ec-4d85-8d44-be8357bc9dcb',
  '1da935b9-d8ee-4dfc-b694-8cf65a41dd2a',
  '1dc5db13-aa2a-47d7-8c82-8ce61f35983d',
  '1de0b57e-7a00-4ea9-a3b0-be68cf6e4bb2',
  '1e4011fa-a4f6-4825-aed8-d09ff5e86341',
  '1e98e329-a238-4dfd-8944-d2dc5c838ee3',
  '1ec0a086-74a4-43ca-8ab6-484fc63f617e',
  '1f2de7d2-b775-471d-94fc-b50abf13018c',
  '1f4d564d-d735-4074-8e21-c8d87ad52d09',
  '1f75b7b9-afa1-443f-99a5-2a8eec52aa64',
  '1f8bb627-0d28-4886-aa2f-8941aa9c38c3',
  '1f993a1a-626c-4666-bbf1-690648fe0e45',
  '20085a87-4867-44c4-8b86-34392ef838c7',
  '2018e259-c7f4-4738-bb03-0afba35e9fc1',
  '202febe4-740e-449d-aa15-7e23cedc8081',
  '203d583b-fb12-4b0b-8d05-dff5d5e6ab8d',
  '206aa82f-c852-4553-bd7d-96b27f82ee07',
  '206e6f1d-b1ba-4eea-aae7-c696c4649de5',
  '20854b6e-28c6-4887-b292-a3949c47e803',
  '209a5388-d536-443d-b4dd-979fa3109401',
  '20c64449-1617-4877-b8f5-2b48f00cd87c',
  '20ce1f07-1141-4c91-9404-862be0263afe',
  '20d658e4-3caa-42dc-9dd0-cfe4dc824ade',
  '2142ce78-078c-47ce-a529-40cfbf3eafb6',
  '21bfdbbc-df6b-493d-9602-52d5389615c9',
  '2219181d-e13a-48e9-b8f3-5911689f23a2',
  '222dc174-e662-4dfc-9626-aacec2e78e0e',
  '2273c8fe-d8eb-4c11-93ef-f1e840e28291',
  '237d7484-5fd1-4341-a896-201970ac73b7',
  '23feeb9a-5106-482c-b126-fdf4c23d95f1',
  '24148413-c9fe-44c3-9c79-6424fe9c4297',
  '2415379d-db56-4982-822a-a95803949043',
  '241be843-dd72-4a69-a0aa-7bf5708010e5',
  '24283f08-8307-4fac-9d83-b23578d7d271',
  '24305da8-cf3b-45fd-ba0f-9ceaa0def513',
  '2433e8ee-ac3c-4935-93c8-04a1fddb42c7',
  '2460cfc1-0281-4b6b-b861-f093c3ad55e2',
  '246b6a08-83d3-4ad7-bc7b-11d5bb79ea58',
  '247cd618-1db4-4c17-b3a0-a088da9df7c8',
  '247d6196-f5dc-4677-ba18-1eebf996d8b8',
  '24bf123b-84ef-4003-8127-f95b8865380b',
  '250f0310-cc5a-4e29-81b7-00f61ef12412',
  '25c258dd-876a-4a2e-acbb-c75ae859808d',
  '25c5659f-77db-4f03-8289-9172d67b2a67',
  '25e5d453-4b9f-4382-a78f-743fbdb4e534',
  '2659806a-a290-4a91-988f-072eba3bf511',
  '267cf7cd-0794-47f2-9fe6-2eea46cc5437',
  '26880a9e-7003-49f1-bf8f-fd1668d990af',
  '26c95348-d695-4239-9fc4-0529d5d6820d',
  '26d43ad4-c22b-4161-987a-b0fa6282ace7',
  '26f9d9d9-9ee0-44c7-a59a-cf31e1092e61',
  '26fc16fb-4025-46e0-92e0-959e3d994eb0',
  '2747b6c2-598a-4d61-9766-1535106191ac',
  '281565a6-ff79-4448-80ed-32d7b41c714a',
  '28d862ea-9f59-4e2a-b001-4273890debbe',
  '296a7c6e-c79e-4f1b-8fce-baca0a2818cd',
  '29ea3c69-64a9-4d08-b8a2-656d4a79acc6',
  '2a3860e7-0222-4d1f-bec5-7eddaf611018',
  '2b45176e-cd6c-4500-abc2-39af2ee1b6fe',
  '2c136dab-3327-4fe9-bc1f-ab08f935c07a',
  '2c579ab3-864f-48d8-b1b8-7c8d5948dc4a',
  '2c5c9607-2715-49a1-9f2f-cf3eca4215d2',
  '2c770e42-71d7-4be5-b00d-a42126968d12',
  '2ca3b99e-1c03-436e-adbb-770ea4393fd8'
];

// ==================== MAIN FUNCTION ====================

/**
 * Deletes all rows that contain any UUID from the UUID_LIST
 * Deletes from bottom to top to avoid row index shifting issues
 */
function deleteRowsByUUID() {
  const spreadsheet = SpreadsheetApp.getActiveSpreadsheet();
  const sheet = spreadsheet.getSheetByName(DELETE_CONFIG.SHEET_NAME);

  if (!sheet) {
    SpreadsheetApp.getUi().alert(`Sheet "${DELETE_CONFIG.SHEET_NAME}" not found!`);
    return;
  }

  // Convert UUID_LIST to a Set for faster lookup
  const uuidSet = new Set(UUID_LIST);

  // Get the UUID column number
  const uuidColNumber = columnLetterToNumber(DELETE_CONFIG.UUID_COLUMN);

  // Get the last row with data
  const lastRow = sheet.getLastRow();

  // Get all UUID values from the column
  const uuidRange = sheet.getRange(DELETE_CONFIG.FIRST_DATA_ROW, uuidColNumber, lastRow - DELETE_CONFIG.FIRST_DATA_ROW + 1);
  const uuidValues = uuidRange.getValues();

  // Collect row numbers to delete (in reverse order)
  const rowsToDelete = [];

  uuidValues.forEach((row, index) => {
    const uuid = row[0];
    if (uuidSet.has(uuid)) {
      rowsToDelete.push(DELETE_CONFIG.FIRST_DATA_ROW + index);
    }
  });

  // Delete rows from bottom to top to avoid index shifting
  rowsToDelete.reverse();

  // Show confirmation dialog
  const ui = SpreadsheetApp.getUi();
  const response = ui.alert(
    'Confirm Deletion',
    `Found ${rowsToDelete.length} row(s) to delete.\n\nDo you want to proceed?`,
    ui.ButtonSet.YES_NO
  );

  if (response !== ui.Button.YES) {
    ui.alert('Deletion cancelled.');
    return;
  }

  // Delete the rows
  rowsToDelete.forEach(rowNumber => {
    sheet.deleteRow(rowNumber);
  });

  SpreadsheetApp.getUi().alert(`Successfully deleted ${rowsToDelete.length} row(s)!`);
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
