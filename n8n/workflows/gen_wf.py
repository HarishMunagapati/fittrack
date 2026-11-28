import json

nodes = []
conn = {}

def N(id, name, type_, ver, params, pos, cred=None, on_error=None, extra=None):
    n = {"parameters": params, "id": id, "name": name, "type": type_,
         "typeVersion": ver, "position": pos}
    if cred:
        n["credentials"] = cred
    if on_error:
        n["onError"] = on_error
    if extra:
        n.update(extra)
    nodes.append(n)
    return name

def C(src, dst, out=0):
    conn.setdefault(src, {"main": [[], []]})
    while len(conn[src]["main"]) <= out:
        conn[src]["main"].append([])
    conn[src]["main"][out].append({"node": dst, "type": "main", "index": 0})

def C1(src, dst):
    conn.setdefault(src, {"main": [[]]})
    conn[src]["main"][0].append({"node": dst, "type": "main", "index": 0})

TG = {"telegramApi": {"id": "telegram-api-credential"}}
GH = {"githubApi": {"id": "github-cred-id"}}

# ---------- cron nudges ----------
meals = [("Breakfast", "0 10 * * *", "🍳 *Breakfast Time!*", 100),
         ("Lunch", "0 13 * * *", "🍽️ *Lunch Time!*", 300),
         ("Dinner", "0 19 * * *", "🥗 *Dinner Time!*", 500)]

for cat, cron, text, y in meals:
    trig = N(f"trigger_{cat.lower()}", f"Cron {cat}", "n8n-nodes-base.scheduleTrigger", 1.2,
             {"rule": {"interval": [{"field": "cronExpression", "expression": cron}]}},
             [100, y])
    fetch = N(f"github_fetch_{cat.lower()}", f"Fetch {cat} YAML", "n8n-nodes-base.github", 1,
              {"repository": "fittrack", "owner": "HarishMunagapati",
               "filePath": "logs/{{ $now.format('YYYY-MM-DD') }}.yaml", "token": "your_github_pat_here",
               "resource": "file", "operation": "get", "options": {}},
              [300, y], on_error="continueRegularOutput")
    check_js = ("const c = ($json && $json.content ? Buffer.from($json.content, 'base64').toString() : '').replace(/\"/g, '');\n"
                "return { found: c.includes('category: " + cat + "') };")
    check = N(f"check_{cat.lower()}", f"Check {cat} Category", "n8n-nodes-base.code", 2,
              {"jsCode": check_js},
              [500, y])
    iff = N(f"if_{cat.lower()}_logged", f"Is {cat} Logged?", "n8n-nodes-base.if", 1,
            {"conditions": {"boolean": [{"value1": "={{ $json.found }}", "value2": True}]}},
            [700, y])
    prompt = N(f"prompt_{cat.lower()}", f"Prompt {cat}", "n8n-nodes-base.telegram", 1.1,
               {"chatId": "your_chat_id_here", "text": text,
                "additionalFields": {"parse_mode": "Markdown"},
                "replyMarkup": "keyboard",
                "keyboard": {"keyboard": [[{"text": f"Log {cat}"}]], "resize_keyboard": True}},
               [900, y - 20], cred=TG)
    C1(trig, fetch); C1(fetch, check); C1(check, iff)
    C(iff, prompt, out=1)  # found -> skip; not found -> prompt

# ---------- water reminders ----------
water = N("water_reminder_trigger", "Water Reminder", "n8n-nodes-base.scheduleTrigger", 1.2,
          {"rule": {"interval": [
              {"field": "cronExpression", "expression": "0 11 * * *"},
              {"field": "cronExpression", "expression": "0 15 * * *"},
              {"field": "cronExpression", "expression": "0 20 * * *"}]}},
          [100, 1400])
water_msg = N("water_reminder_message", "Water Reminder Message", "n8n-nodes-base.telegram", 1.1,
              {"chatId": "your_chat_id_here",
               "text": "💧 *Water check* — drink a glass and log it on the dashboard.",
               "additionalFields": {"parse_mode": "Markdown"}},
              [300, 1400], cred=TG)
C1(water, water_msg)

# ---------- one-time setup ----------
setup = N("set_commands_trigger", "Set Bot Commands", "n8n-nodes-base.manualTrigger", 1, {}, [100, 1600])
setcmd = N("set_telegram_commands", "Set Telegram Commands", "n8n-nodes-base.httpRequest", 4.1,
           {"method": "POST",
            "url": "=https://api.telegram.org/botyour_bot_token_here/setMyCommands",
            "sendBody": True, "specifyBody": "json",
            "jsonBody": "={{ JSON.stringify({ commands: [{ command: 'menu', description: 'Log a meal' }, { command: 'today', description: 'Today totals' }, { command: 'undo', description: 'Remove the last meal' }, { command: 'help', description: 'Show help' }] }) }}",
            "options": {}},
           [300, 1600])
C1(setup, setcmd)

# ---------- photo cleanup ----------
cleanup_trig = N("cleanup_photos_trigger", "Cleanup Expired Photos", "n8n-nodes-base.scheduleTrigger", 1.2,
                 {"rule": {"interval": [{"field": "cronExpression", "expression": "0 * * * *"}]}},
                 [100, 1800])
find_expired = N("find_expired_photos", "Find Expired Photos", "n8n-nodes-base.code", 2,
                 {"mode": "runOnceForAllItems", "jsCode": r"""
const sd = $getWorkflowStaticData('global');
sd.pending = sd.pending || {};
const STALE_MS = 30 * 60 * 1000;
const now = Date.now();
const out = [];
for (const chatId of Object.keys(sd.pending)) {
  const p = sd.pending[chatId];
  if (p && p.ts && now - p.ts > STALE_MS) {
    if (p.vision && p.vision.image) out.push({ json: { image: p.vision.image } });
    delete sd.pending[chatId];
  }
}
return out;
"""}, [300, 1800])
delete_expired = N("delete_expired_photo", "Delete Expired Photo", "n8n-nodes-base.github", 1,
                   {"repository": "fittrack", "owner": "HarishMunagapati",
                    "filePath": "={{ $json.image }}",
                    "token": "your_github_pat_here",
                    "resource": "file", "operation": "delete",
                    "commitMessage": "=Remove abandoned meal photo via n8n"},
                   [500, 1800], cred=GH, on_error="continueRegularOutput")
C1(cleanup_trig, find_expired)
C1(find_expired, delete_expired)

# ---------- polling ----------
load = N("load_offset", "Load Offset", "n8n-nodes-base.code", 2,
         {"jsCode": "const sd = $getWorkflowStaticData('global');\nreturn [{ json: { offset: sd.lastUpdateId ? sd.lastUpdateId + 1 : 0 } }];"},
         [100, 800])
get = N("telegram_get_updates", "Get Telegram Updates", "n8n-nodes-base.httpRequest", 4.1,
        {"method": "GET",
         "url": "=https://api.telegram.org/botyour_bot_token_here/getUpdates",
         "sendQuery": True,
         "queryParameters": {"parameters": [{"name": "offset", "value": "={{ $json.offset }}"}]},
         "options": {"response": {"response": {"neverError": True}}}},
        [300, 800], on_error="continueRegularOutput")
parse = N("parse_telegram_updates", "Parse Updates & Advance Offset", "n8n-nodes-base.code", 2,
          {"jsCode": r"""
const res = $json;
if (!res || !res.ok || !Array.isArray(res.result) || res.result.length === 0) return [];
const out = [];
let maxId = 0;
for (const u of res.result) {
  if (u.update_id > maxId) maxId = u.update_id;
  if (u.message) out.push({ json: { message: u.message, updateId: u.update_id } });
}
return out;
"""}, [500, 800])
auth = N("check_authorized_user", "Authorized User?", "n8n-nodes-base.if", 1,
         {"conditions": {"string": [{"value1": "={{ String($json.message.chat.id) }}",
                                     "value2": "your_chat_id_here"}]}},
         [700, 800])
unauth = N("send_unauthorized_reply", "Send Unauthorized Reply", "n8n-nodes-base.telegram", 1.1,
           {"chatId": "={{ $json.message.chat.id }}",
            "text": "⛔ *Unauthorized Access.* You are not authorized to use this bot.",
            "additionalFields": {"parse_mode": "Markdown"}},
           [900, 900], cred=TG)

interp = N("interpret_message", "Interpret Message", "n8n-nodes-base.code", 2,
           {"jsCode": r"""
const sd = $getWorkflowStaticData('global');
sd.pending = sd.pending || {};
const out = [];
const timeRe = /^\d{1,2}:\d{2}$/;
const STALE_MS = 30 * 60 * 1000;
// Canonical meal categories; compare letters only so 'pre-workout', 'Pre Workout'
// and 'early morning' all resolve to the same name.
const CATS = ['Breakfast', 'Lunch', 'Dinner', 'Snack', 'Pre-workout', 'Post-workout',
  'Early Morning', 'Mid-morning', 'Afternoon', 'Evening', 'Night'];
const normCat = (s) => CATS.find(c => c.toLowerCase().replace(/[^a-z]/g, '') ===
  String(s).toLowerCase().replace(/[^a-z]/g, ''));
const input = $input.all();

for (let idx = 0; idx < input.length; idx++) {
  const msg = input[idx].json.message;
  const chatId = String(msg.chat.id);
  const text = (msg.text || '').trim();
  const photos = Array.isArray(msg.photo) ? msg.photo : [];
  const fileId = photos.length ? photos[photos.length - 1].file_id : null;

  const push = (obj) => out.push({ json: obj, pairedItem: { item: idx } });
  // A discarded photo estimate leaves its uploaded image behind; delete it.
  const cleanup = (p) => {
    if (p && p.vision && p.vision.image) {
      push({ action: 'cleanup', chatId, image: p.vision.image });
    }
  };

  let pend = sd.pending[chatId];
  if (pend && pend.ts && Date.now() - pend.ts > STALE_MS) {
    cleanup(pend);
    delete sd.pending[chatId];
    pend = undefined;
  }

  const cmd = text.split('@')[0];
  if (cmd === '/menu' || cmd === '/start') {
    cleanup(pend);
    delete sd.pending[chatId];
    push({ action: 'menu', chatId });
    continue;
  }
  if (cmd === '/help') {
    push({ action: 'help', chatId });
    continue;
  }
  if (cmd === '/today') {
    push({ action: 'today', chatId });
    continue;
  }
  if (cmd === '/undo') {
    push({ action: 'undo', chatId });
    continue;
  }
  // Prayer logging: /pray <name> [HH:MM] (time defaults to now)
  const prayMatch = text.match(/^\/?(?:pray|dua|supplication)\s+(\w+)(?:\s+(\d{1,2}:\d{2}))?$/i);
  if (prayMatch) {
    cleanup(pend);
    const _t = new Date();
    push({ action: 'log_prayer', chatId,
           prayer: prayMatch[1][0].toUpperCase() + prayMatch[1].slice(1),
           time: prayMatch[2] || String(_t.getHours()).padStart(2, '0') + ':' + String(_t.getMinutes()).padStart(2, '0') });
    continue;
  }
  // Meditation logging: /meditate <minutes>
  const medMatch = text.match(/^\/?(?:meditate|meditation|m)\s+(\d+)$/i);
  if (medMatch) {
    cleanup(pend);
    push({ action: 'log_meditation', chatId, duration: parseInt(medMatch[1]) });
    continue;
  }
  // Sleep logging: /sleep 7.5 (replaces today's sleep_hours)
  const sleepMatch = text.match(/^\/?(?:sleep|slept)\s+(\d+(?:\.\d+)?)$/i);
  if (sleepMatch) {
    cleanup(pend);
    push({ action: 'log_sleep', chatId, hours: parseFloat(sleepMatch[1]) });
    continue;
  }
  const lm = text.match(/^log\s+(.+)$/i);
  if (lm) {
    const category = normCat(lm[1]);
    if (category) {
      cleanup(pend);
      sd.pending[chatId] = { category, step: 'await_input', ts: Date.now() };
      push({ action: 'ask', chatId, category });
      continue;
    }
  }

  if (pend && pend.step === 'await_confirm') {
    if (fileId) {
      // Resending a photo replaces the vision estimate.
      cleanup(pend);
      push({ action: 'vision', chatId, category: pend.category, fileId });
      continue;
    }
    if (/^yes$/i.test(text)) {
      const v = pend.vision;
      delete sd.pending[chatId];
      push({ action: 'log', chatId, category: pend.category, time: v.time,
             items: v.items, calories: v.calories, protein: v.protein,
             image: v.image || '' });
      continue;
    }
    let p = text.split('|').map(s => s.trim());
    if (/^no$/i.test(p[0])) p = p.slice(1);
    let category = pend.category;
    let time = pend.vision.time;
    let i = 0;
    for (let guard = 0; guard < 2; guard++) {
      if (timeRe.test(p[i] || '')) { time = p[i]; i++; continue; }
      const cat = normCat(p[i] || '');
      if (cat) { category = cat; i++; continue; }
      break;
    }
    const items = p[i] ? [p[i]] : pend.vision.items;
    const sumC = pend.vision.calories.reduce((a, b) => a + (parseInt(b) || 0), 0);
    const sumP = pend.vision.protein.reduce((a, b) => a + (parseInt(b) || 0), 0);
    const calories = parseInt(p[i + 1]) || sumC;
    const protein = parseInt(p[i + 2]) || sumP;
    delete sd.pending[chatId];
    push({ action: 'log', chatId, category, time,
           items, calories: [calories], protein: [protein],
           image: pend.vision.image || '' });
    continue;
  }

  if (pend && pend.step === 'await_input') {
    if (fileId) {
      push({ action: 'vision', chatId, category: pend.category, fileId });
      continue;
    }
    if (text) {
      const p = text.split('|').map(s => s.trim());
      const _now = new Date();
      let time = String(_now.getHours()).padStart(2, '0') + ':' + String(_now.getMinutes()).padStart(2, '0');
      let i = 0;
      if (timeRe.test(p[0])) { time = p[0]; i = 1; }
      if (p.length >= i + 3) {
        delete sd.pending[chatId];
        push({ action: 'log', chatId, category: pend.category, time,
               items: [p[i]], calories: [parseInt(p[i + 1]) || 0], protein: [parseInt(p[i + 2]) || 0] });
        continue;
      }
      push({ action: 'hint', chatId });
      continue;
    }
  }

  if (fileId) {
    // Photo without a meal selected: infer the category from the clock.
    const _now = new Date();
    const h = _now.getHours();
    const category = h < 11 ? 'Breakfast' : h < 15 ? 'Lunch' : h < 21 ? 'Dinner' : 'Snack';
    push({ action: 'vision', chatId, category, fileId });
    continue;
  }

  push({ action: 'help', chatId });
}
return out;
"""}, [900, 800])

is_log = N("is_log_action", "Is Log Action?", "n8n-nodes-base.if", 1,
           {"conditions": {"boolean": [{"value1": "={{ ['log', 'log_prayer', 'log_meditation', 'log_sleep'].includes($json.action) }}", "value2": True}]}}, [1100, 800])
is_today = N("is_today_action", "Is Today Action?", "n8n-nodes-base.if", 1,
             {"conditions": {"string": [{"value1": "={{ $json.action }}", "value2": "today"}]}}, [1300, 800])
is_undo = N("is_undo_action", "Is Undo Action?", "n8n-nodes-base.if", 1,
            {"conditions": {"string": [{"value1": "={{ $json.action }}", "value2": "undo"}]}}, [1500, 800])
is_cleanup = N("is_cleanup_action", "Is Cleanup Action?", "n8n-nodes-base.if", 1,
               {"conditions": {"string": [{"value1": "={{ $json.action }}", "value2": "cleanup"}]}},
               [1700, 700])
delete_cleanup = N("delete_cleanup_photo", "Delete Cleanup Photo", "n8n-nodes-base.github", 1,
                   {"repository": "fittrack", "owner": "HarishMunagapati",
                    "filePath": "={{ $json.image }}",
                    "token": "your_github_pat_here",
                    "resource": "file", "operation": "delete",
                    "commitMessage": "=Remove abandoned meal photo via n8n"},
                   [1900, 700], cred=GH, on_error="continueRegularOutput")
is_vision = N("is_vision_action", "Is Vision Action?", "n8n-nodes-base.if", 1,
              {"conditions": {"string": [{"value1": "={{ $json.action }}", "value2": "vision"}]}}, [1700, 800])
is_ask = N("is_ask_action", "Is Ask Action?", "n8n-nodes-base.if", 1,
           {"conditions": {"string": [{"value1": "={{ $json.action }}", "value2": "ask"}]}}, [1700, 950])
is_menu = N("is_menu_action", "Is Menu Action?", "n8n-nodes-base.if", 1,
            {"conditions": {"string": [{"value1": "={{ $json.action }}", "value2": "menu"}]}}, [1700, 1100])

ask = N("ask_input", "Ask For Meal", "n8n-nodes-base.telegram", 1.1,
        {"chatId": "={{ $json.chatId }}",
         "text": "=Send a photo, or reply: 'Name | Calories | Protein'\nOptional time first: '12:30 | Name | 400 | 35'."},
        [1900, 950], cred=TG)
menu = N("send_menu", "Send Menu", "n8n-nodes-base.telegram", 1.1,
         {"chatId": "={{ $json.chatId }}", "text": "🍽️ *Main Menu* — what would you like to log?",
          "additionalFields": {"parse_mode": "Markdown"},
          "replyMarkup": "keyboard",
          "keyboard": {"keyboard": [[{"text": "Log Breakfast"}, {"text": "Log Lunch"}],
                                    [{"text": "Log Dinner"}, {"text": "Log Snack"}]],
                       "resize_keyboard": True}},
         [1900, 1100], cred=TG)
helpn = N("help_message", "Help Message", "n8n-nodes-base.telegram", 1.1,
          {"chatId": "={{ $json.chatId }}",
           "text": "🍽️ *Meal Logging* — Tap /menu or say 'Log Breakfast/Lunch/Dinner/Snack'\n⏰ *Prayer* — /pray <Name> <Time> e.g. '/pray Fajr 05:30'\n🧘 *Meditation* — /meditate <minutes> e.g. '/meditate 15'\n😴 *Sleep* — /sleep <hours> e.g. '/sleep 7.5'\n📊 *Today* — /today for today's totals\n⏪ *Undo* — /undo to remove the last entry\n📝 *Format* — For meals: 'Name | Calories | Protein'"},
          [1900, 1250], cred=TG)

getfile = N("get_telegram_file", "Get Telegram File", "n8n-nodes-base.httpRequest", 4.1,
            {"method": "GET",
             "url": "=https://api.telegram.org/botyour_bot_token_here/getFile",
             "sendQuery": True,
             "queryParameters": {"parameters": [{"name": "file_id", "value": "={{ $json.fileId }}"}]},
             "options": {"response": {"response": {"neverError": True}}}},
            [1900, 800])
download = N("download_photo", "Download Photo", "n8n-nodes-base.httpRequest", 4.1,
             {"method": "GET",
              "url": "=https://api.telegram.org/file/botyour_bot_token_here/{{ $json.result.file_path }}",
              "options": {"response": {"response": {"responseFormat": "file", "outputPropertyName": "data"}}}},
             [2100, 800])

# shortcut: reads in-memory binary (n8n default); with N8N_DEFAULT_BINARY_DATA_MODE=filesystem
# swap bin.data for await this.helpers.getBinaryDataBuffer(0, 'data').
prepare = N("prepare_image", "Prepare Image", "n8n-nodes-base.code", 2,
            {"mode": "runOnceForEachItem", "jsCode": r"""
const item = $input.item;
const bin = item.binary && item.binary.data;
if (!bin || !bin.data) return { json: { imageBase64: '', imagePath: '' } };
const category = $('Interpret Message').item.json.category;
const _now = new Date();
const _ymd = _now.getFullYear() + '-' + String(_now.getMonth() + 1).padStart(2, '0') + '-' + String(_now.getDate()).padStart(2, '0');
const _hms = String(_now.getHours()).padStart(2, '0') + String(_now.getMinutes()).padStart(2, '0') + String(_now.getSeconds()).padStart(2, '0');
const path = 'media/' + _ymd + '/' + category.toLowerCase() + '-' + _hms + '.jpg';
return { json: { imageBase64: bin.data, imagePath: path }, binary: item.binary };
"""}, [2300, 800])

vision = N("vision_analysis", "Vision Analysis", "n8n-nodes-base.httpRequest", 4.1,
           {"method": "POST", "url": "https://your_llm_api_url",
            "sendHeaders": True, "sendBody": True, "contentType": "multipart-form-data",
            "bodyParameters": {"parameters": [
                {"name": "model", "value": "gpt-4o"},
                {"name": "prompt", "value": "=Analyze this {{ $('Interpret Message').item.json.category }} meal photo. Reply with ONLY a JSON object, no markdown: {\"items\":[\"food\"],\"calories\":[100],\"protein\":[10]}. One entry per food item; calories in kcal, protein in grams; arrays must be the same length."}]},
            "sendBinaryData": True, "binaryPropertyName": "data"},
           [2500, 800], cred={"httpHeaderAuth": {"id": "freellmapi-credential"}},
           on_error="continueRegularOutput")

store = N("store_image", "Store Image", "n8n-nodes-base.httpRequest", 4.1,
          {"method": "PUT",
           "url": "=https://api.github.com/repos/HarishMunagapati/fittrack/contents/{{ $('Prepare Image').item.json.imagePath }}",
           "sendHeaders": True,
           "headerParameters": {"parameters": [
               {"name": "Authorization", "value": "=Bearer your_github_pat_here"},
               {"name": "Accept", "value": "application/vnd.github+json"},
               {"name": "X-GitHub-Api-Version", "value": "2022-11-28"}]},
           "sendBody": True, "specifyBody": "json",
           "jsonBody": "={{ JSON.stringify({ message: 'Add meal photo ' + $('Prepare Image').item.json.imagePath, content: $('Prepare Image').item.json.imageBase64 }) }}",
           "options": {}},
          [2700, 800], on_error="continueRegularOutput")

parsev = N("parse_vision", "Parse Vision", "n8n-nodes-base.code", 2,
           {"mode": "runOnceForEachItem", "jsCode": r"""
const src = $('Interpret Message').item.json;

// Normalize the provider response: OpenAI-style choices[].message.content, a raw
// JSON string, or a plain object. Strip markdown fences and any chatter around it.
let raw = $('Vision Analysis').item.json || {};
if (raw.choices && raw.choices[0] && raw.choices[0].message) raw = raw.choices[0].message.content;
if (raw && typeof raw === 'object' && raw.content !== undefined) raw = raw.content;
let text = typeof raw === 'string' ? raw : JSON.stringify(raw);
text = text.trim().replace(/^```(?:json)?/i, '').replace(/```$/, '').trim();
const s = text.indexOf('{');
const e = text.lastIndexOf('}');
if (s !== -1 && e > s) text = text.slice(s, e + 1);
let data = {};
try { data = JSON.parse(text); } catch (err) { data = {}; }

const arr = v => Array.isArray(v) ? v : (v === undefined || v === null || v === '' ? [] : [v]);
let items = arr(data.items || data.food).map(x => String(x).trim()).filter(Boolean);
let calories = arr(data.calories || data.kcal).map(x => Math.round(Number(x) || 0));
let protein = arr(data.protein).map(x => Math.round(Number(x) || 0));
const failed = items.length === 0;
const n = Math.max(items.length, calories.length, protein.length, 1);
while (items.length < n) items.push('Item ' + (items.length + 1));
while (calories.length < n) calories.push(0);
while (protein.length < n) protein.push(0);

// Get image from Store output (GitHub uploads the photo and returns the path).
const stored = $input.item.json || {};
const newImagePath = stored.content && stored.content.path ? stored.content.path : '';

// Accumulate images: support multiple photos per meal via pipe-delimited storage.
const sd = $getWorkflowStaticData('global');
const pendingImages = (sd.pending && sd.pending[src.chatId] && sd.pending[src.chatId].vision && sd.pending[src.chatId].vision.images) || '';
const delimiter = pendingImages && newImagePath ? '|' : '';
const allImages = pendingImages + delimiter + newImagePath;

const _now = new Date();
const time = String(_now.getHours()).padStart(2, '0') + ':' + String(_now.getMinutes()).padStart(2, '0');
sd.pending = sd.pending || {};
sd.pending[src.chatId] = { category: src.category, step: 'await_confirm', ts: Date.now(),
  vision: { items, calories, protein, time, image: allImages, images: allImages } };
return { json: { chatId: src.chatId, category: src.category, items, calories, protein,
                 time, image: allImages, failed } };
"""}, [2900, 800])
confirm = N("confirm_vision", "Confirm Vision", "n8n-nodes-base.telegram", 1.1,
            {"chatId": "={{ $json.chatId }}",
             "text": "={{ $json.failed ? $json.category + ': I could not read that photo. Reply: Name | Calories | Protein' : $json.category + ' estimate: ' + $json.items.join(', ') + ' — ' + $json.calories.join('+') + ' kcal, ' + $json.protein.join('+') + ' g protein.\\nIs this correct? Reply Yes, or No | Category | Name | Cals | Prot.' }}"},
            [3100, 800], cred=TG)

fetch_today = N("fetch_today_summary", "Fetch Today Summary", "n8n-nodes-base.github", 1,
               {"repository": "fittrack", "owner": "HarishMunagapati",
                "filePath": "logs/{{ $now.format('YYYY-MM-DD') }}.yaml", "token": "your_github_pat_here",
                "resource": "file", "operation": "get", "options": {}},
               [1300, 500], cred=GH, on_error="continueRegularOutput")
summarize = N("summarize_today", "Summarize Today", "n8n-nodes-base.code", 2,
              {"mode": "runOnceForEachItem", "jsCode": r"""
const src = $('Interpret Message').item.json;
const gh = $input.item.json || {};
let raw = gh.content ? Buffer.from(gh.content, 'base64').toString('utf-8') : '';
if (!raw.trim()) {
  return { json: { chatId: src.chatId, text: 'No log for today yet.' } };
}
const lines = raw.split('\n');
const sm = raw.match(/^sleep_hours:\s*([\d.]+)/m);
const sleepLine = sm && parseFloat(sm[1]) > 0 ? '\n😴 Sleep: ' + sm[1] + ' h' : '';
const mealsIdx = lines.findIndex(l => /^meals:\s*(\[\s*\])?\s*$/.test(l));
let cal = 0, prot = 0;
const cats = [];
if (mealsIdx !== -1) {
  for (let i = mealsIdx + 1; i < lines.length; i++) {
    const line = lines[i];
    if (line.trim() !== '' && !/^\s/.test(line)) break;
    const cat = line.match(/^\s+- category:\s*"?([^"\n]+)"?/);
    if (cat) cats.push(cat[1].trim());
    const m = line.match(/^\s+(calories|protein):\s*(.+)$/);
    if (m) {
      const total = (m[2].match(/\d+/g) || []).reduce((a, b) => a + Number(b), 0);
      if (m[1] === 'calories') cal += total; else prot += total;
    }
  }
}
if (!cats.length && mealsIdx === -1) {
  const c = raw.match(/^calories:\s*(\d+)/m);
  const p = raw.match(/^protein:\s*(\d+)/m);
  cal = c ? Number(c[1]) : 0;
  prot = p ? Number(p[1]) : 0;
  if (cal || prot) {
    return { json: { chatId: src.chatId,
      text: 'Today: ' + cal + ' kcal, ' + prot + ' g protein (no meal breakdown).' + sleepLine } };
  }
}
const text = cats.length
  ? 'Today: ' + cats.length + ' meal' + (cats.length === 1 ? '' : 's') + ' — ' + cal + ' kcal, ' + prot + ' g protein.\n' + cats.join(', ')
  : 'No meals logged today yet.';
return { json: { chatId: src.chatId, text: text + sleepLine } };
"""}, [1500, 500])
today_msg = N("today_summary_message", "Today Summary Message", "n8n-nodes-base.telegram", 1.1,
              {"chatId": "={{ $json.chatId }}", "text": "={{ $json.text }}"},
              [1700, 500], cred=TG)

fetch_undo = N("fetch_today_undo", "Fetch Today Undo", "n8n-nodes-base.github", 1,
               {"repository": "fittrack", "owner": "HarishMunagapati",
                "filePath": "logs/{{ $now.format('YYYY-MM-DD') }}.yaml", "token": "your_github_pat_here",
                "resource": "file", "operation": "get", "options": {}},
               [1300, 350], cred=GH, on_error="continueRegularOutput",
               extra={"executeOnce": True})
remove_meal = N("remove_last_meal", "Remove Last Meal", "n8n-nodes-base.code", 2,
                {"mode": "runOnceForAllItems", "jsCode": r"""
const actions = $('Interpret Message').all().map(i => i.json).filter(a => a && a.action === 'undo');
const gh = $input.first().json || {};
let old = '';
let sha;
if (gh.content) {
  old = Buffer.from(gh.content, 'base64').toString('utf-8');
  sha = gh.sha;
}

function removeLast(raw) {
  const lines = raw.split('\n');
  const mealsIdx = lines.findIndex(l => /^meals:\s*(\[\s*\])?\s*$/.test(l));
  if (mealsIdx === -1) return null;
  const starts = [];
  for (let i = mealsIdx + 1; i < lines.length; i++) {
    if (/^\s+- /.test(lines[i])) starts.push(i);
    else if (lines[i].trim() !== '' && !/^\s/.test(lines[i])) break;
  }
  if (!starts.length) return null;
  const start = starts[starts.length - 1];
  let end = start;
  for (let i = start + 1; i < lines.length; i++) {
    if (/^\s+\S/.test(lines[i])) end = i;
    else if (lines[i].trim() !== '') break;
  }
  let removeEnd = end;
  while (removeEnd + 1 < lines.length && lines[removeEnd + 1].trim() === '') removeEnd++;
  const cm = lines[start].match(/category:\s*"?([^"\n]+)"?/);
  const block = lines.slice(start, end + 1).join('\n');
  // Handle pipe-delimited images for multiple photos per meal.
  const im = block.match(/^\s+image:\s*"?([^"\n|]+(?:\|[^"\n|]+)*)"?/m);
  const allImages = im ? im[1].split('|').map(s => s.trim()) : [];
  const head = lines.slice(0, start);
  if (starts.length === 1) head[mealsIdx] = 'meals: []';
  return {
    updated: head.concat(lines.slice(removeEnd + 1)).join('\n'),
    category: cm ? cm[1].trim() : 'meal',
    // Return all images for deletion (pipe-delimited string).
    image: allImages.join('|'),
    images: allImages
  };
}

const removed = [];
if (old.trim() && sha) {
  for (const a of actions) {
    const r = removeLast(old);
    if (!r) break;
    old = r.updated;
    // Delete each image in the removed meal.
    const imgsToDelete = r.images || (r.image ? r.image.split('|').map(s => s.trim()) : []);
    if (imgsToDelete.length) {
      for (const img of imgsToDelete) {
        removed.push({ chatId: a.chatId, image: img, text: 'Removed ' + r.category + ' from today.' });
      }
    } else {
      removed.push({ chatId: a.chatId, image: '', text: 'Removed ' + r.category + ' from today.' });
    }
  }
}
const chatId = actions.length ? actions[0].chatId : '';
return { json: { chatId, hasFile: removed.length > 0, newContent: old, sha, removed,
                 text: removed.length ? removed[removed.length - 1].text : 'Nothing to undo today.' } };
"""}, [1500, 350])
fanout_removed = N("fan_out_removed", "Fan Out Removed", "n8n-nodes-base.code", 2,
                  {"mode": "runOnceForAllItems", "jsCode": r"""
const m = $('Remove Last Meal').first().json;
return (m.removed || []).map(r => ({ json: r }));
"""}, [1900, 250])
has_undo = N("has_meal_to_undo", "Has Meal to Undo?", "n8n-nodes-base.if", 1,
             {"conditions": {"boolean": [{"value1": "={{ $json.hasFile }}", "value2": True}]}}, [1700, 350])
update_undo = N("update_after_undo", "Update After Undo", "n8n-nodes-base.github", 1,
                {"repository": "fittrack", "owner": "HarishMunagapati",
                 "filePath": "logs/{{ $now.format('YYYY-MM-DD') }}.yaml", "fileContent": "={{ $json.newContent }}",
                 "sha": "={{ $json.sha }}", "token": "your_github_pat_here",
                 "resource": "file", "operation": "edit", "commitMessage": "=Remove last meal via n8n"},
                [1900, 300], cred=GH, on_error="continueErrorOutput")
has_photo = N("has_photo_to_delete", "Has Photo to Delete?", "n8n-nodes-base.if", 1,
              {"conditions": {"boolean": [{"value1": "={{ $json.image !== '' }}", "value2": True}]}},
              [2100, 250])
del_photo = N("delete_undo_photo", "Delete Photo", "n8n-nodes-base.github", 1,
              {"repository": "fittrack", "owner": "HarishMunagapati",
               "filePath": "={{ $json.image }}",
               "token": "your_github_pat_here",
               "resource": "file", "operation": "delete",
               "commitMessage": "=Remove photo for undone meal via n8n"},
              [2300, 250], cred=GH, on_error="continueRegularOutput")
undo_ok = N("undo_confirmation", "Undo Confirmation", "n8n-nodes-base.telegram", 1.1,
            {"chatId": "={{ $json.chatId }}",
             "text": "={{ '✅ ' + $json.text }}"},
            [2300, 350], cred=TG)
undo_fail = N("undo_failed", "Undo Failed", "n8n-nodes-base.telegram", 1.1,
              {"chatId": "={{ $('Remove Last Meal').first().json.chatId }}",
               "text": "❌ Could not undo. Please try again."},
              [2100, 400], cred=TG)
undo_none = N("nothing_to_undo", "Nothing to Undo", "n8n-nodes-base.telegram", 1.1,
              {"chatId": "={{ $json.chatId }}", "text": "={{ $json.text }}"},
              [1900, 400], cred=TG)

fetchlog = N("fetch_log_for_update", "Fetch Log for Update", "n8n-nodes-base.github", 1,
             {"repository": "fittrack", "owner": "HarishMunagapati",
              "filePath": "logs/{{ $now.format('YYYY-MM-DD') }}.yaml", "token": "your_github_pat_here",
              "resource": "file", "operation": "get", "options": {}},
             [1300, 650], cred=GH, on_error="continueRegularOutput",
             extra={"executeOnce": True})
merge = N("merge_yaml", "Merge YAML", "n8n-nodes-base.code", 2,
          {"mode": "runOnceForAllItems", "jsCode": r"""
const _now = new Date();
const today = _now.getFullYear() + '-' + String(_now.getMonth() + 1).padStart(2, '0') + '-' + String(_now.getDate()).padStart(2, '0');
// All entries from this poll go into one commit: separate writes would each be based
// on the same fetched file and the last one would silently drop the earlier entries.
const acts = $('Interpret Message').all().map(i => i.json);
const actions = acts.filter(a => a && a.action === 'log');
const prayers = acts.filter(a => a && a.action === 'log_prayer');
const meds = acts.filter(a => a && a.action === 'log_meditation');
const sleeps = acts.filter(a => a && a.action === 'log_sleep');

function appendActivity(old, metric, achieved) {
  const entry = '  - metric: ' + JSON.stringify(metric) + '\n    achieved: ' + JSON.stringify(achieved);
  if (!old.trim()) {
    return '# Daily Log for ' + today + '\ndate: ' + today + '\nactivities:\n' + entry;
  }
  const lines = old.split('\n');
  const idx = lines.findIndex(l => /^activities:\s*(\[\s*\])?\s*$/.test(l));
  if (idx === -1) return old.replace(/\s*$/, '') + '\nactivities:\n' + entry;
  lines[idx] = 'activities:';
  let end = idx;
  for (let i = idx + 1; i < lines.length; i++) {
    if (/^\s+\S/.test(lines[i])) end = i;
    else if (lines[i].trim() !== '') break;
  }
  const before = lines.slice(0, idx + 1);
  const block = lines.slice(idx + 1, end + 1);
  const after = lines.slice(end + 1);
  return before.concat(block, entry.split('\n'), after).join('\n');
}

// Sleep is a single daily value: replace the top-level field instead of appending.
function setSleep(old, hours) {
  if (!old.trim()) {
    return '# Daily Log for ' + today + '\ndate: ' + today + '\nsleep_hours: ' + hours;
  }
  if (/^sleep_hours:/m.test(old)) return old.replace(/^sleep_hours:.*$/m, 'sleep_hours: ' + hours);
  return old.replace(/\s*$/, '') + '\nsleep_hours: ' + hours;
}

function appendMeal(old, meal) {
  const lines = old.split('\n');
  const idx = lines.findIndex(l => /^meals:\s*(\[\s*\])?\s*$/.test(l));
  if (!old.trim()) {
    return '# Daily Log for ' + today + '\ndate: ' + today + '\nmeals:\n' + meal;
  }
  if (idx === -1) return old.replace(/\s*$/, '') + '\nmeals:\n' + meal;
  lines[idx] = 'meals:';
  let end = idx;
  for (let i = idx + 1; i < lines.length; i++) {
    if (/^\s+\S/.test(lines[i])) end = i;
    else if (lines[i].trim() !== '') break;
  }
  const before = lines.slice(0, idx + 1);
  const block = lines.slice(idx + 1, end + 1);
  const after = lines.slice(end + 1);
  return before.concat(block, meal.replace(/\n$/, '').split('\n'), after).join('\n');
}

let old = '';
let sha;
for (const f of $input.all()) {
  if (f.json && f.json.content) {
    old = Buffer.from(f.json.content, 'base64').toString('utf-8');
    sha = f.json.sha;
    break;
  }
}

const logged = [];
for (const src of actions) {
  const category = src.category;
  const _nowTime = String(_now.getHours()).padStart(2, '0') + ':' + String(_now.getMinutes()).padStart(2, '0');
  const mealTime = src.time || _nowTime;
  const itemsArr = Array.isArray(src.items) ? src.items : [src.items];
  const calsArr = Array.isArray(src.calories) ? src.calories : [src.calories];
  const protArr = Array.isArray(src.protein) ? src.protein : [src.protein];
  const portions = itemsArr.map(() => '1 serving');
  const image = src.image ? String(src.image) : '';
  const totalCalories = calsArr.reduce((a, b) => a + (parseInt(b) || 0), 0);
  const totalProtein = protArr.reduce((a, b) => a + (parseInt(b) || 0), 0);
  const meal = '  - category: ' + category + '\n' +
    '    time: "' + mealTime + '"\n' +
    '    items: [' + itemsArr.map(x => JSON.stringify(String(x))).join(', ') + ']\n' +
    '    portion: [' + portions.map(x => JSON.stringify(x)).join(', ') + ']\n' +
    '    calories: [' + calsArr.join(', ') + ']\n' +
    '    protein: [' + protArr.join(', ') + ']\n' +
    (image ? '    image: ' + JSON.stringify(image) + '\n' : '');
  old = appendMeal(old, meal);
  logged.push({ chatId: src.chatId, category, time: mealTime, items: itemsArr,
                totalCalories, totalProtein,
                text: '✅ Logged ' + category + ' at ' + mealTime + ': ' + itemsArr.join(', ') +
                      ' — ' + totalCalories + ' kcal, ' + totalProtein + ' g protein' });
}

for (const src of prayers) {
  old = appendActivity(old, 'Prayer - ' + src.prayer, src.time);
  logged.push({ chatId: src.chatId, text: '✅ Logged ' + src.prayer + ' prayer at ' + src.time });
}
for (const src of meds) {
  old = appendActivity(old, 'Meditation', src.duration + ' min');
  logged.push({ chatId: src.chatId, text: '✅ Logged meditation — ' + src.duration + ' min' });
}
for (const src of sleeps) {
  old = setSleep(old, src.hours);
  logged.push({ chatId: src.chatId, text: '✅ Logged sleep: ' + src.hours + ' h' });
}

const labels = actions.map(a => a.category)
  .concat(prayers.map(p => p.prayer + ' prayer'))
  .concat(meds.length ? ['Meditation'] : [])
  .concat(sleeps.length ? ['Sleep'] : []);
return { json: { newContent: old, sha: sha, hasFile: !!sha,
                 chatId: (actions[0] || prayers[0] || meds[0] || sleeps[0] || {}).chatId || '',
                 commitMessage: 'Log ' + labels.join(', ') + ' via n8n',
                 logged } };
"""}, [1500, 650])
has_file = N("has_existing_file", "Has Existing File?", "n8n-nodes-base.if", 1,
             {"conditions": {"boolean": [{"value1": "={{ $json.hasFile }}", "value2": True}]}}, [1700, 650])
commit = "={{ $('Merge YAML').first().json.commitMessage }}"
update = N("update_github_file", "Update GitHub File", "n8n-nodes-base.github", 1,
           {"repository": "fittrack", "owner": "HarishMunagapati",
            "filePath": "logs/{{ $now.format('YYYY-MM-DD') }}.yaml",
            "fileContent": "={{ $('Merge YAML').first().json.newContent }}",
            "sha": "={{ $('Merge YAML').first().json.sha }}", "token": "your_github_pat_here",
            "resource": "file", "operation": "edit", "commitMessage": commit},
           [1900, 600], cred=GH, on_error="continueErrorOutput",
           extra={"retryOnFail": True, "maxTries": 3, "waitBetweenTries": 2000})
create = N("create_github_file", "Create GitHub File", "n8n-nodes-base.github", 1,
           {"repository": "fittrack", "owner": "HarishMunagapati",
            "filePath": "logs/{{ $now.format('YYYY-MM-DD') }}.yaml",
            "fileContent": "={{ $('Merge YAML').first().json.newContent }}",
            "token": "your_github_pat_here",
            "resource": "file", "operation": "create", "commitMessage": commit},
           [1900, 700], cred=GH, on_error="continueErrorOutput",
           extra={"retryOnFail": True, "maxTries": 3, "waitBetweenTries": 2000})

fanout = N("fan_out_logged", "Fan Out Logged", "n8n-nodes-base.code", 2,
           {"mode": "runOnceForAllItems", "jsCode": r"""
const m = $('Merge YAML').first().json;
return (m.logged || []).map(l => ({ json: l }));
"""}, [2100, 550])

log_ok = N("log_confirmation", "Log Confirmation", "n8n-nodes-base.telegram", 1.1,
           {"chatId": "={{ $json.chatId }}", "text": "={{ $json.text }}"},
           [2300, 600], cred=TG)
log_fail = N("log_failed", "Log Failed", "n8n-nodes-base.telegram", 1.1,
             {"chatId": "={{ $('Merge YAML').first().json.chatId }}",
              "text": "❌ Could not save your meal to GitHub. Please try again."},
             [2100, 750], cred=TG)

# ---------- wiring ----------
poll = N("poll_schedule_trigger", "Poll Telegram Schedule", "n8n-nodes-base.scheduleTrigger", 1.2,
         {"rule": {"interval": [{"field": "cronExpression",
                                 "expression": "={{ 60 % 10 === 0 ? '*/' + 10 + ' * * * * *' : 'invalid POLL_SECONDS: must divide 60' }}"}]}},
         [100, 800])
C1(poll, load)
C1(load, get)
C1(get, parse)
C1(parse, auth)
C(auth, interp, out=0)
C(auth, unauth, out=1)
C1(interp, is_log)
C(is_log, fetchlog, out=0)
C(is_log, is_today, out=1)
C(is_today, fetch_today, out=0)
C(is_today, is_undo, out=1)
C(is_undo, fetch_undo, out=0)
C(is_undo, is_cleanup, out=1)
C(is_cleanup, delete_cleanup, out=0)
C(is_cleanup, is_vision, out=1)
C(is_vision, getfile, out=0)
C(is_vision, is_ask, out=1)
C(is_ask, ask, out=0)
C(is_ask, is_menu, out=1)
C(is_menu, menu, out=0)
C(is_menu, helpn, out=1)
C1(fetch_today, summarize)
C1(summarize, today_msg)
C1(fetch_undo, remove_meal)
C1(remove_meal, has_undo)
C(has_undo, update_undo, out=0)
C(has_undo, undo_none, out=1)
C(update_undo, undo_fail, out=1)
C1(update_undo, fanout_removed)
C1(fanout_removed, has_photo)
C(has_photo, undo_ok, out=0)
C(has_photo, del_photo, out=0)
C(has_photo, undo_ok, out=1)
C1(getfile, download)
C1(download, prepare)
C1(prepare, vision)
C1(vision, store)
C1(store, parsev)
C1(parsev, confirm)
C1(fetchlog, merge)
C1(merge, has_file)
C(has_file, update, out=0)
C(has_file, create, out=1)
C(update, fanout, out=0)
C(create, fanout, out=0)
C(create, update, out=1)
C1(fanout, log_ok)
C(update, log_fail, out=1)

from pathlib import Path

wf = {"name": "FitTrack", "nodes": nodes, "connections": conn}

out_path = Path(__file__).resolve().parent / "fittrack.json"
with open(out_path, "w") as f:
    json.dump(wf, f, indent=2)
    f.write("\n")
print("nodes:", len(nodes))
