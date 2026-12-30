/**
 * Optional: receive leads in a Google Sheet. NOT tested against a live Google account.
 *
 * 1. In a new Google Sheet, open Extensions > Apps Script and paste this file in.
 * 2. Project Settings > Script properties: add LEAD_SECRET with the value of
 *    LEAD_WEBHOOK_SECRET from the landing page's .env file.
 * 3. Deploy > New deployment > Web app. Run as: Me. Access: Anyone.
 * 4. In .env, set LEAD_WEBHOOK_URL to the web app address and LEAD_WEBHOOK_SECRET_IN_BODY to 1.
 */
const COLUMNS = ["id", "created_at", "name", "company", "email", "phone", "service", "message", "source", "marketing"];

function doPost(e) {
  const lock = LockService.getScriptLock();
  try {
    const lead = JSON.parse(e.postData.contents);
    const secret = PropertiesService.getScriptProperties().getProperty("LEAD_SECRET");
    if (!secret || lead.secret !== secret) return reply({ ok: false, error: "Wrong secret" });

    lock.waitLock(10000);
    const book = SpreadsheetApp.getActiveSpreadsheet();
    const sheet = book.getSheetByName("Leads") || book.insertSheet("Leads");
    if (sheet.getLastRow() === 0) sheet.appendRow(COLUMNS);

    // A retried lead must not be added twice.
    const ids = sheet.getRange(1, 1, sheet.getLastRow(), 1).getValues().flat();
    if (!ids.includes(lead.id)) sheet.appendRow(COLUMNS.map((name) => lead[name]));
    return reply({ ok: true });
  } catch (error) {
    return reply({ ok: false, error: String(error) });
  } finally {
    lock.releaseLock();
  }
}

function reply(result) {
  return ContentService.createTextOutput(JSON.stringify(result)).setMimeType(ContentService.MimeType.JSON);
}
