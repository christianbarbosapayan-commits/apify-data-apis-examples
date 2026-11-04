/**
 * Apify Runner for Google Sheets (ocius-data Actors).
 *
 * Runs any Apify Actor synchronously and writes its dataset to the active sheet.
 * Install: Extensions > Apps Script, paste this file, save, reload the spreadsheet.
 * Then use the "Apify" menu. See README.md in this folder.
 *
 * The API token is stored in your user properties (PropertiesService), never in the sheet
 * or in this code. Other editors of the spreadsheet cannot read it.
 *
 * API used: POST https://api.apify.com/v2/acts/{actorId}/run-sync-get-dataset-items
 * (https://docs.apify.com/api/v2). The synchronous endpoint waits up to 300 seconds;
 * longer runs return HTTP 408. Apps Script executions are limited to 6 minutes.
 */

var APIFY_API = 'https://api.apify.com/v2';
var TOKEN_KEY = 'APIFY_TOKEN';
var LAST_RUN_KEY = 'APIFY_LAST_RUN';
var MAX_ITEMS = 1000;          // Upper limit of results charged and returned per run.
var MAX_CELL_CHARS = 50000;    // Google Sheets limit per cell.

function onOpen() {
  SpreadsheetApp.getUi()
    .createMenu('Apify')
    .addItem('Run Actor and write results to this sheet', 'promptAndRun')
    .addItem('Run the last Actor again', 'runLast')
    .addSeparator()
    .addItem('Set API token', 'setToken')
    .addItem('Remove API token', 'removeToken')
    .addToUi();
}

function setToken() {
  var ui = SpreadsheetApp.getUi();
  var res = ui.prompt('Apify API token',
    'Paste your token from Apify Console > Settings > API & Integrations. It is stored only for your Google account.',
    ui.ButtonSet.OK_CANCEL);
  if (res.getSelectedButton() !== ui.Button.OK) return;
  var token = res.getResponseText().trim();
  if (!token) return;
  PropertiesService.getUserProperties().setProperty(TOKEN_KEY, token);
  ui.alert('Token saved.');
}

function removeToken() {
  PropertiesService.getUserProperties().deleteProperty(TOKEN_KEY);
  SpreadsheetApp.getUi().alert('Token removed.');
}

function promptAndRun() {
  var ui = SpreadsheetApp.getUi();
  var actorRes = ui.prompt('Actor',
    'Actor to run, for example ocius-data/google-news-reliable',
    ui.ButtonSet.OK_CANCEL);
  if (actorRes.getSelectedButton() !== ui.Button.OK) return;
  var actor = actorRes.getResponseText().trim();
  if (!actor) return;

  var inputRes = ui.prompt('Actor input (JSON)',
    'Example: {"queries": ["heat pump"], "maxArticlesPerQuery": 20}. Leave empty to use the Actor defaults.',
    ui.ButtonSet.OK_CANCEL);
  if (inputRes.getSelectedButton() !== ui.Button.OK) return;
  var inputText = inputRes.getResponseText().trim() || '{}';
  try {
    JSON.parse(inputText);
  } catch (e) {
    ui.alert('The input is not valid JSON: ' + e.message);
    return;
  }

  PropertiesService.getDocumentProperties().setProperty(LAST_RUN_KEY,
    JSON.stringify({ actor: actor, input: inputText }));
  runAndWrite_(actor, inputText, SpreadsheetApp.getActiveSheet());
}

/**
 * Runs the last Actor and input used in this spreadsheet. Usable from a time-driven trigger
 * (Apps Script > Triggers), in which case the results go to the first sheet.
 */
function runLast() {
  var saved = PropertiesService.getDocumentProperties().getProperty(LAST_RUN_KEY);
  if (!saved) {
    notify_('No previous run in this spreadsheet. Use "Run Actor and write results to this sheet" first.');
    return;
  }
  var cfg = JSON.parse(saved);
  var ss = SpreadsheetApp.getActiveSpreadsheet();
  var sheet = ss.getActiveSheet() || ss.getSheets()[0];
  runAndWrite_(cfg.actor, cfg.input, sheet);
}

function runAndWrite_(actor, inputText, sheet) {
  var token = PropertiesService.getUserProperties().getProperty(TOKEN_KEY);
  if (!token) {
    notify_('Set your Apify API token first (Apify > Set API token).');
    return;
  }
  // The API accepts "username~actor-name" or the Actor ID.
  var actorId = encodeURIComponent(actor.replace('/', '~'));
  var url = APIFY_API + '/acts/' + actorId +
    '/run-sync-get-dataset-items?format=json&clean=true&maxItems=' + MAX_ITEMS;

  SpreadsheetApp.getActiveSpreadsheet().toast('Running ' + actor + '. This can take up to 5 minutes.', 'Apify', 10);
  var response = UrlFetchApp.fetch(url, {
    method: 'post',
    contentType: 'application/json',
    headers: { Authorization: 'Bearer ' + token },
    payload: inputText,
    muteHttpExceptions: true,
    timeoutSeconds: 330
  });

  var code = response.getResponseCode();
  if (code === 408) {
    notify_('The run took more than 300 seconds. Lower the limits in the input, or start the run in Apify Console and import the dataset.');
    return;
  }
  if (code < 200 || code >= 300) {
    notify_('Apify returned HTTP ' + code + ': ' + response.getContentText().slice(0, 500));
    return;
  }

  var items = JSON.parse(response.getContentText());
  if (!Array.isArray(items) || items.length === 0) {
    notify_('The run finished without results.');
    return;
  }
  writeItems_(sheet, items);
  SpreadsheetApp.getActiveSpreadsheet().toast(items.length + ' rows written to "' + sheet.getName() + '".', 'Apify', 10);
}

/** Writes one row per item. Nested objects and lists are written as JSON text. */
function writeItems_(sheet, items) {
  var headers = [];
  var seen = {};
  items.forEach(function (item) {
    Object.keys(item).forEach(function (key) {
      if (!seen[key]) { seen[key] = true; headers.push(key); }
    });
  });
  var rows = items.map(function (item) {
    return headers.map(function (key) { return toCell_(item[key]); });
  });
  sheet.clearContents();
  sheet.getRange(1, 1, 1, headers.length).setValues([headers]).setFontWeight('bold');
  sheet.getRange(2, 1, rows.length, headers.length).setValues(rows);
  sheet.setFrozenRows(1);
}

function toCell_(value) {
  if (value === null || value === undefined) return '';
  if (typeof value === 'object') value = JSON.stringify(value);
  if (typeof value === 'string' && value.length > MAX_CELL_CHARS) value = value.slice(0, MAX_CELL_CHARS - 3) + '...';
  return value;
}

/** Shows a dialog when a user started the run, and logs when a trigger did. */
function notify_(message) {
  try {
    SpreadsheetApp.getUi().alert(message);
  } catch (e) {
    console.log(message);
  }
}
