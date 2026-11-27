// Dashboard logic for FitTrack. Reads data.json + profile.json produced by build.py.

let masterGraphHistory = [];
let profileData = {};
let activeData = emptyView('Today');
let activeGraphData = [];
let chartPointCache = [];
let adherencePointCache = [];
const seriesVisibility = { weight: true, weightTarget: true, calories: true, caloriesTarget: true };
const adherenceVisibility = { protein: true, water: true, steps: true };

function localDate(d = new Date()) {
  return new Date(d.getTime() - d.getTimezoneOffset() * 60000).toISOString().slice(0, 10);
}

function daysAgo(dateStr, n) {
  const d = new Date(dateStr + 'T00:00:00');
  d.setDate(d.getDate() - n);
  return localDate(d);
}

function positive(entries, key) {
  return entries.map(e => Number(e[key])).filter(v => v > 0);
}

function avg(entries, key) {
  const vals = positive(entries, key);
  return vals.length ? vals.reduce((a, b) => a + b, 0) / vals.length : 0;
}

function latestValue(entries, key) {
  for (const e of entries) {
    const v = Number(e[key]);
    if (v > 0) return v;
  }
  return 0;
}

function recentEntries(n) {
  if (!masterGraphHistory.length) return [];
  const anchor = masterGraphHistory[0].date;
  const start = daysAgo(anchor, n - 1);
  return masterGraphHistory.filter(e => e.date >= start && e.date <= anchor);
}

function setText(id, value) {
  const el = document.getElementById(id);
  if (el) el.textContent = value;
}

function esc(t) {
  const d = document.createElement('div');
  d.textContent = t ?? '';
  return d.innerHTML;
}

function emptyView(label) {
  return {
    label,
    entries: [],
    calories: { today: 0, goal: profileData.tdee || 0, remaining: 0, net: 0 },
    macros: {
      protein: { today: 0, goal: profileData.protein_target || 0, unit: 'g', weekAvg: 0 },
      carbs: { today: 0, goal: profileData.carbs_target || 0, unit: 'g', weekAvg: 0 },
      fat: { today: 0, goal: profileData.fat_target || 0, unit: 'g', weekAvg: 0 },
      water: { today: 0, goal: profileData.water_target || 0, unit: 'L', weekAvg: 0 }
    },
    steps: { today: 0, goal: profileData.stepsGoal || 0, remaining: 0 },
    workouts: []
  };
}

function summarize(entries, label) {
  if (!entries.length) return emptyView(label);
  const latest = entries[0];
  const cal = Math.round(avg(entries, 'calories'));
  const calGoal = latest.caloriesTarget || profileData.tdee || 0;
  const net = Math.round(entries.reduce((s, e) => s + (Number(e.calories) || 0) - (Number(e.workoutCalories) || 0), 0) / entries.length);
  const stepGoal = latest.stepsGoal || profileData.stepsGoal || 0;
  const steps = Math.round(avg(entries, 'steps'));
  const week = recentEntries(7);
  const macro = (key, unit, fallback) => {
    const round = key === 'water' ? v => Math.round(v * 10) / 10 : v => Math.round(v);
    return {
      today: round(avg(entries, key)),
      goal: latest[key + 'Target'] || fallback,
      unit,
      weekAvg: round(avg(week, key))
    };
  };
  return {
    label,
    entries,
    calories: { today: cal, goal: calGoal, remaining: Math.round(calGoal - cal), net },
    macros: {
      protein: macro('protein', 'g', profileData.protein_target || 0),
      carbs: macro('carbs', 'g', profileData.carbs_target || 0),
      fat: macro('fat', 'g', profileData.fat_target || 0),
      water: macro('water', 'L', profileData.water_target || 0)
    },
    steps: { today: steps, goal: stepGoal, remaining: Math.round(stepGoal - steps) },
    workouts: entries.flatMap(e => e.workouts || [])
  };
}

async function loadData() {
  try {
    const [dataRes, profileRes] = await Promise.all([fetch('data.json'), fetch('profile.json')]);
    if (profileRes.ok) profileData = await profileRes.json();
    if (dataRes.ok) {
      const data = await dataRes.json();
      if (Array.isArray(data) && data.length) {
        masterGraphHistory = data;
        activeGraphData = data;
        setText('last-updated', `Latest log: ${data[0].date}`);
      }
    }
  } catch (e) {
    console.warn('Could not load data', e);
  }
  setGlobalTimeframe('today');
}

function setGlobalTimeframe(tfKey, btn) {
  if (btn) {
    document.querySelectorAll('.time-tab').forEach(b => b.classList.remove('active'));
    btn.classList.add('active');
  }
  const startEl = document.getElementById('start-date');
  const endEl = document.getElementById('end-date');
  if (startEl) startEl.value = '';
  if (endEl) endEl.value = '';

  if (!masterGraphHistory.length) {
    activeData = emptyView('No data');
    activeGraphData = [];
    renderAll();
    return;
  }

  const todayStr = localDate();
  let entries = masterGraphHistory;
  let label = 'All Time (Avg)';

  if (tfKey === 'today') {
    const latest = masterGraphHistory[0];
    entries = [latest];
    label = latest.date === todayStr ? 'Today' : `Latest (${latest.date})`;
    activeGraphData = masterGraphHistory.slice(0, 2);
  } else if (tfKey === 'thisWeek') {
    const weekStr = daysAgo(todayStr, 6);
    entries = masterGraphHistory.filter(e => e.date >= weekStr);
    label = 'This Week (Avg)';
    activeGraphData = entries;
  } else if (tfKey === 'thisMonth') {
    entries = masterGraphHistory.filter(e => e.date >= todayStr.slice(0, 7) + '-01');
    label = 'This Month (Avg)';
    activeGraphData = entries;
  } else {
    activeGraphData = masterGraphHistory;
  }

  activeData = summarize(entries, label);
  renderAll();
}

function applyCustomRange() {
  const startVal = document.getElementById('start-date').value;
  const endVal = document.getElementById('end-date').value;
  if (!startVal || !endVal) return;
  document.querySelectorAll('.time-tab').forEach(b => b.classList.remove('active'));
  const entries = masterGraphHistory.filter(e => e.date >= startVal && e.date <= endVal);
  activeGraphData = entries;
  activeData = summarize(entries, 'Custom Range');
  renderAll();
}

function toggleSeries(key, visible) {
  seriesVisibility[key] = visible;
  const chip = document.getElementById(`toggle-${key}`);
  if (chip) chip.classList.toggle('active', visible);
  renderMultiChart();
}

function toggleAdherence(key, visible) {
  adherenceVisibility[key] = visible;
  const chip = document.getElementById(`toggle-adh-${key}`);
  if (chip) chip.classList.toggle('active', visible);
  renderAdherenceChart();
}

function renderAll() {
  renderCalories();
  renderMacros();
  renderSteps();
  renderWorkouts();
  renderBody();
  renderAdherence();
  renderWeekly();
  renderMultiChart();
  renderAdherenceChart();
}

function renderCalories() {
  const c = activeData.calories;
  setText('calories-today', c.today.toLocaleString());
  setText('calories-goal', c.goal.toLocaleString());
  setText('calories-remaining', c.remaining.toLocaleString());
  setText('calories-net', c.net.toLocaleString());
  setText('calories-tdee', profileData.tdee ? profileData.tdee.toLocaleString() : '—');
  const pct = c.goal > 0 ? Math.round((c.today / c.goal) * 100) : null;
  const fill = document.getElementById('calories-fill');
  if (fill) {
    fill.style.width = `${pct === null ? 0 : Math.min(pct, 100)}%`;
    const track = fill.parentElement;
    if (track) track.setAttribute('aria-valuenow', pct === null ? 0 : Math.min(pct, 100));
  }
  const weekAvg = Math.round(avg(recentEntries(7), 'calories'));
  setText('calories-pct', activeData.entries.length && pct !== null
    ? `${pct}% of target · 7d avg ${weekAvg.toLocaleString()}`
    : '');
}

function renderMacros() {
  Object.entries(activeData.macros).forEach(([key, m]) => {
    const logged = m.today > 0;
    setText(`${key}-today`, logged ? `${m.today}${m.unit}` : 'Not logged');
    setText(`${key}-goal`, `${m.goal}${m.unit}`);
    const pct = m.goal > 0 ? Math.min(Math.round((m.today / m.goal) * 100), 100) : 0;
    const fill = document.getElementById(`${key}-fill`);
    if (fill) {
      fill.style.width = `${pct}%`;
      const track = fill.parentElement;
      if (track) track.setAttribute('aria-valuenow', pct);
    }
    const meta = document.getElementById(`${key}-meta`);
    if (meta) {
      if (m.goal <= 0) meta.textContent = 'Not tracked';
      else if (!logged) meta.textContent = m.weekAvg > 0 ? `Not logged today · 7d avg ${m.weekAvg}${m.unit}` : 'Not logged';
      else meta.textContent = `${Math.round((m.today / m.goal) * 100)}% of target · 7d avg ${m.weekAvg}${m.unit}`;
    }
  });
}

function renderSteps() {
  const s = activeData.steps;
  setText('steps-today', s.today.toLocaleString());
  setText('steps-goal', s.goal.toLocaleString());
  setText('steps-remaining', s.remaining.toLocaleString());
  const pct = s.goal > 0 ? Math.round((s.today / s.goal) * 100) : null;
  const weekAvg = Math.round(avg(recentEntries(7), 'steps'));
  setText('steps-pct', activeData.entries.length && pct !== null
    ? `${pct}% of goal · 7d avg ${weekAvg.toLocaleString()}`
    : '');
}

function renderWorkouts() {
  const list = document.getElementById('workout-list');
  if (!list) return;
  list.innerHTML = activeData.workouts.length
    ? activeData.workouts.map(w => {
      const detail = [w.intensity, w.duration ? `${w.duration}m` : '', `${w.calories || 0} cal`].filter(Boolean).join(' · ');
      return `<div class="workout-item"><span><strong>${esc(w.exercise)}</strong></span><span>${esc(detail)}</span></div>`;
    }).join('')
    : '<p class="empty-state">No workouts logged.</p>';
}

function renderBody() {
  const all = masterGraphHistory;
  const weight = latestValue(all, 'weight');
  setText('body-weight', weight ? weight.toFixed(1) : '—');
  setText('body-bmi', profileData.bmi ?? '—');

  const week = recentEntries(7);
  const weights = week.filter(e => Number(e.weight) > 0);
  if (weights.length >= 2) {
    const change = Number(weights[0].weight) - Number(weights[weights.length - 1].weight);
    setText('body-change', `${change > 0 ? '+' : ''}${change.toFixed(1)} kg`);
  } else {
    setText('body-change', '—');
  }

  setText('body-range', profileData.healthy_weight_min
    ? `${profileData.healthy_weight_min}–${profileData.healthy_weight_max}`
    : '—');
  const bodyFat = latestValue(all, 'bodyFat');
  setText('body-fat', bodyFat ? `${bodyFat.toFixed(1)}%` : '—');
  const waist = latestValue(all, 'waist');
  setText('body-waist', waist ? `${waist.toFixed(1)} cm` : '—');
  const sleep = latestValue(all, 'sleepHours');
  setText('body-sleep', sleep ? `${sleep.toFixed(1)} h` : '—');
  const hr = latestValue(all, 'restingHr');
  setText('body-hr', hr ? `${Math.round(hr)} bpm` : '—');
}

function renderAdherence() {
  const entries = activeData.entries;
  const adh = (key, targetKey) => {
    const vals = entries.map(e => {
      const v = Number(e[key]) || 0;
      const t = Number(e[targetKey]) || 0;
      return v > 0 && t > 0 ? (v / t) * 100 : null;
    }).filter(v => v !== null);
    return vals.length ? `${Math.round(vals.reduce((a, b) => a + b, 0) / vals.length)}%` : '—';
  };
  setText('adh-cal', adh('calories', 'caloriesTarget'));
  setText('adh-protein', adh('protein', 'proteinTarget'));
  setText('adh-water', adh('water', 'waterTarget'));
  setText('adh-steps', adh('steps', 'stepsGoal'));
  setText('streak-log', masterGraphHistory.length ? `${logStreak()}d` : '—');
  setText('streak-steps', masterGraphHistory.length ? `${stepStreak()}d` : '—');
  setText('streak-water', masterGraphHistory.length ? `${waterStreak()}d` : '—');
}

function renderWeekly() {
  const week = recentEntries(7);
  setText('week-logged', week.length ? `${week.length}/7` : '—');
  setText('week-cal', week.length ? Math.round(avg(week, 'calories')).toLocaleString() : '—');
  const weights = week.filter(e => Number(e.weight) > 0);
  if (weights.length >= 2) {
    const change = Number(weights[0].weight) - Number(weights[weights.length - 1].weight);
    setText('week-weight', `${change > 0 ? '+' : ''}${change.toFixed(1)} kg`);
  } else {
    setText('week-weight', '—');
  }
  const hit = week.filter(e => Number(e.steps) > 0 && Number(e.steps) >= Number(e.stepsGoal || 0)).length;
  setText('week-steps', week.length ? `${hit}/${week.length}` : '—');
}

function logStreak() {
  const dates = new Set(masterGraphHistory.map(e => e.date));
  if (!dates.size) return 0;
  let d = masterGraphHistory[0].date;
  let n = 0;
  while (dates.has(d)) {
    n++;
    d = daysAgo(d, 1);
  }
  return n;
}

function stepStreak() {
  const byDate = new Map(masterGraphHistory.map(e => [e.date, e]));
  if (!byDate.size) return 0;
  let d = masterGraphHistory[0].date;
  let n = 0;
  while (byDate.has(d)) {
    const e = byDate.get(d);
    if ((Number(e.steps) || 0) < (Number(e.stepsGoal) || 0)) break;
    n++;
    d = daysAgo(d, 1);
  }
  return n;
}

function waterStreak() {
  const byDate = new Map(masterGraphHistory.map(e => [e.date, e]));
  if (!byDate.size) return 0;
  let d = masterGraphHistory[0].date;
  let n = 0;
  while (byDate.has(d)) {
    const e = byDate.get(d);
    const goal = Number(e.waterTarget) || 0;
    if (goal <= 0 || (Number(e.water) || 0) < goal) break;
    n++;
    d = daysAgo(d, 1);
  }
  return n;
}

function cssVar(name) {
  return getComputedStyle(document.documentElement).getPropertyValue(name).trim();
}

function prepCanvas(canvas, height) {
  const ctx = canvas.getContext('2d');
  const dpr = window.devicePixelRatio || 1;
  const rect = canvas.getBoundingClientRect();
  const width = rect.width || canvas.parentElement.clientWidth || 600;
  canvas.width = width * dpr;
  canvas.height = height * dpr;
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  ctx.clearRect(0, 0, width, height);
  return { ctx, width, height };
}

function emptyChart(ctx, width, height, color) {
  ctx.fillStyle = color;
  ctx.font = '13px system-ui';
  ctx.textAlign = 'center';
  ctx.fillText('No data for this range', width / 2, height / 2);
}

function drawXLabels(ctx, history, getX, y, color) {
  ctx.fillStyle = color;
  ctx.font = '10px system-ui';
  ctx.textAlign = 'center';
  const step = Math.max(1, Math.ceil(history.length / 8));
  history.forEach((h, i) => {
    if (i % step !== 0 && i !== history.length - 1) return;
    const boundary = i === 0 || i === history.length - 1 ||
      (i > 0 && history[i - 1].date.slice(0, 4) !== h.date.slice(0, 4));
    ctx.fillText(boundary ? h.date : h.date.slice(5), getX(i), y);
  });
}

function renderMultiChart() {
  const canvas = document.getElementById('multiChart');
  if (!canvas) return;
  const { ctx, width, height } = prepCanvas(canvas, 320);
  const history = [...activeGraphData].reverse();
  const muted = cssVar('--muted');
  if (!history.length) {
    emptyChart(ctx, width, height, muted);
    chartPointCache = [];
    return;
  }

  const padL = 52, padR = 56, padT = 24, padB = 42;
  const cw = width - padL - padR;
  const ch = height - padT - padB;
  const primary = cssVar('--primary');
  const border = cssVar('--border');
  const card = cssVar('--card');

  const weights = history.map(h => Number(h.weight)).filter(v => v > 0);
  const cals = history.flatMap(h => [h.calories, h.caloriesTarget]).map(Number).filter(v => v > 0);
  const goalWeight = Number(profileData.ideal_weight) || 0;
  const weightScale = weights.slice();
  if (seriesVisibility.weightTarget && goalWeight > 0) weightScale.push(goalWeight);
  const minW = (weightScale.length ? Math.min(...weightScale) : 70) - 2;
  const maxW = (weightScale.length ? Math.max(...weightScale) : 70) + 2;
  const minC = (cals.length ? Math.min(...cals) : (profileData.tdee || 0)) - 200;
  const maxC = (cals.length ? Math.max(...cals) : (profileData.tdee || 0)) + 200;
  const spanW = maxW - minW || 1;
  const spanC = maxC - minC || 1;

  const getX = i => padL + (history.length === 1 ? cw / 2 : (i / (history.length - 1)) * cw);
  const getY = (v, min, span) => padT + ch - ((v - min) / span) * ch;

  ctx.strokeStyle = border;
  ctx.lineWidth = 1;
  ctx.setLineDash([3, 5]);
  ctx.font = '10px system-ui';
  for (let i = 0; i <= 4; i++) {
    const y = padT + ch - (i / 4) * ch;
    ctx.beginPath();
    ctx.moveTo(padL, y);
    ctx.lineTo(width - padR, y);
    ctx.stroke();
    if (seriesVisibility.weight || seriesVisibility.weightTarget) {
      ctx.fillStyle = primary;
      ctx.textAlign = 'right';
      ctx.fillText(`${(minW + (spanW / 4) * i).toFixed(0)}`, padL - 8, y + 3);
    }
    if (seriesVisibility.calories || seriesVisibility.caloriesTarget) {
      ctx.fillStyle = '#f59e0b';
      ctx.textAlign = 'left';
      ctx.fillText(`${Math.round(minC + (spanC / 4) * i)}`, width - padR + 8, y + 3);
    }
  }
  ctx.setLineDash([]);
  ctx.lineJoin = 'round';
  ctx.lineCap = 'round';

  ctx.font = '10px system-ui';
  if (seriesVisibility.weight || seriesVisibility.weightTarget) {
    ctx.fillStyle = primary;
    ctx.textAlign = 'left';
    ctx.fillText('kg', 4, padT - 8);
  }
  if (seriesVisibility.calories || seriesVisibility.caloriesTarget) {
    ctx.fillStyle = '#f59e0b';
    ctx.textAlign = 'right';
    ctx.fillText('kcal', width - 4, padT - 8);
  }

  const drawSeries = (key, color, min, span, dash = []) => {
    if (!seriesVisibility[key]) return;
    ctx.strokeStyle = color;
    ctx.lineWidth = key.includes('Target') ? 1.5 : 2.5;
    ctx.setLineDash(dash);
    ctx.beginPath();
    let started = false;
    history.forEach((h, i) => {
      const v = Number(h[key]);
      if (!(v > 0)) { started = false; return; }
      const x = getX(i);
      const y = getY(v, min, span);
      if (!started) { ctx.moveTo(x, y); started = true; } else ctx.lineTo(x, y);
    });
    ctx.stroke();
    ctx.setLineDash([]);
    ctx.fillStyle = color;
    history.forEach((h, i) => {
      const v = Number(h[key]);
      if (!(v > 0)) return;
      ctx.beginPath();
      ctx.arc(getX(i), getY(v, min, span), 3, 0, Math.PI * 2);
      ctx.fill();
    });
  };

  const goalY = goalWeight > 0 ? getY(goalWeight, minW, spanW) : null;
  if (seriesVisibility.weightTarget && goalY !== null && goalY >= padT && goalY <= padT + ch) {
    ctx.strokeStyle = '#ef4444';
    ctx.lineWidth = 1.5;
    ctx.setLineDash([5, 5]);
    ctx.beginPath();
    ctx.moveTo(padL, goalY);
    ctx.lineTo(width - padR, goalY);
    ctx.stroke();
    ctx.setLineDash([]);
  }

  drawSeries('caloriesTarget', '#fbbf24', minC, spanC, [4, 4]);
  drawSeries('calories', '#f59e0b', minC, spanC);

  if (seriesVisibility.weight) {
    const area = ctx.createLinearGradient(0, padT, 0, padT + ch);
    area.addColorStop(0, 'rgba(16, 185, 129, 0.20)');
    area.addColorStop(1, 'rgba(16, 185, 129, 0)');
    ctx.fillStyle = area;
    let segment = [];
    const flushArea = () => {
      if (segment.length > 1) {
        ctx.beginPath();
        ctx.moveTo(segment[0].x, padT + ch);
        segment.forEach(p => ctx.lineTo(p.x, p.y));
        ctx.lineTo(segment[segment.length - 1].x, padT + ch);
        ctx.closePath();
        ctx.fill();
      }
      segment = [];
    };
    history.forEach((h, i) => {
      const w = Number(h.weight);
      if (!(w > 0)) { flushArea(); return; }
      segment.push({ x: getX(i), y: getY(w, minW, spanW) });
    });
    flushArea();

    ctx.strokeStyle = primary;
    ctx.lineWidth = 3;
    ctx.beginPath();
    let started = false;
    history.forEach((h, i) => {
      const w = Number(h.weight);
      if (!(w > 0)) { started = false; return; }
      const x = getX(i);
      const y = getY(w, minW, spanW);
      if (!started) { ctx.moveTo(x, y); started = true; } else ctx.lineTo(x, y);
    });
    ctx.stroke();
    history.forEach((h, i) => {
      const w = Number(h.weight);
      if (!(w > 0)) return;
      ctx.fillStyle = card;
      ctx.strokeStyle = primary;
      ctx.lineWidth = 3;
      ctx.beginPath();
      ctx.arc(getX(i), getY(w, minW, spanW), 5, 0, Math.PI * 2);
      ctx.fill();
      ctx.stroke();
    });
  }

  drawXLabels(ctx, history, getX, padT + ch + 20, muted);

  chartPointCache = history.map((h, i) => {
    const w = Number(h.weight);
    const y = w > 0 ? getY(w, minW, spanW) : padT + ch / 2;
    return { x: getX(i), y, item: h };
  });
}

function renderAdherenceChart() {
  const canvas = document.getElementById('adherenceChart');
  if (!canvas) return;
  const { ctx, width, height } = prepCanvas(canvas, 260);
  const history = [...activeGraphData].reverse();
  const muted = cssVar('--muted');
  if (!history.length) {
    emptyChart(ctx, width, height, muted);
    adherencePointCache = [];
    return;
  }

  const padL = 44, padR = 20, padT = 20, padB = 40;
  const cw = width - padL - padR;
  const ch = height - padT - padB;
  const border = cssVar('--border');
  const colors = { protein: '#3b82f6', water: '#06b6d4', steps: '#8b5cf6' };
  const series = [
    ['protein', 'proteinTarget'],
    ['water', 'waterTarget'],
    ['steps', 'stepsGoal']
  ].filter(([k]) => adherenceVisibility[k]);

  const values = [];
  series.forEach(([k, t]) => history.forEach(h => {
    const v = Number(h[k]) || 0;
    const goal = Number(h[t]) || 0;
    if (v > 0 && goal > 0) values.push((v / goal) * 100);
  }));
  const maxVal = Math.max(120, Math.ceil(Math.max(0, ...values) / 20) * 20);

  const getX = i => padL + (history.length === 1 ? cw / 2 : (i / (history.length - 1)) * cw);
  const getY = v => padT + ch - (v / maxVal) * ch;

  ctx.strokeStyle = border;
  ctx.lineWidth = 1;
  ctx.setLineDash([3, 5]);
  ctx.font = '10px system-ui';
  for (let i = 0; i <= 4; i++) {
    const y = padT + ch - (i / 4) * ch;
    ctx.beginPath();
    ctx.moveTo(padL, y);
    ctx.lineTo(width - padR, y);
    ctx.stroke();
    ctx.fillStyle = muted;
    ctx.textAlign = 'right';
    ctx.fillText(`${Math.round((maxVal / 4) * i)}%`, padL - 8, y + 3);
  }
  ctx.setLineDash([]);

  const y100 = getY(100);
  ctx.strokeStyle = muted;
  ctx.lineWidth = 1;
  ctx.setLineDash([2, 4]);
  ctx.beginPath();
  ctx.moveTo(padL, y100);
  ctx.lineTo(width - padR, y100);
  ctx.stroke();
  ctx.setLineDash([]);
  ctx.lineJoin = 'round';
  ctx.lineCap = 'round';

  series.forEach(([k, t]) => {
    ctx.strokeStyle = colors[k];
    ctx.lineWidth = 2.5;
    ctx.beginPath();
    let started = false;
    history.forEach((h, i) => {
      const v = Number(h[k]) || 0;
      const goal = Number(h[t]) || 0;
      if (!(v > 0 && goal > 0)) { started = false; return; }
      const x = getX(i);
      const y = getY((v / goal) * 100);
      if (!started) { ctx.moveTo(x, y); started = true; } else ctx.lineTo(x, y);
    });
    ctx.stroke();
    ctx.fillStyle = colors[k];
    history.forEach((h, i) => {
      const v = Number(h[k]) || 0;
      const goal = Number(h[t]) || 0;
      if (!(v > 0 && goal > 0)) return;
      ctx.beginPath();
      ctx.arc(getX(i), getY((v / goal) * 100), 3, 0, Math.PI * 2);
      ctx.fill();
    });
  });

  drawXLabels(ctx, history, getX, padT + ch + 18, muted);

  adherencePointCache = history.map((h, i) => {
    let y = padT + ch / 2;
    for (const [k, t] of series) {
      const v = Number(h[k]) || 0;
      const goal = Number(h[t]) || 0;
      if (v > 0 && goal > 0) { y = getY((v / goal) * 100); break; }
    }
    return { x: getX(i), y, item: h };
  });
}

function attachTooltip(canvasId, getPoints, format) {
  const canvas = document.getElementById(canvasId);
  if (!canvas) return;
  let tip = document.getElementById(`${canvasId}-tooltip`);
  if (!tip) {
    tip = document.createElement('div');
    tip.id = `${canvasId}-tooltip`;
    Object.assign(tip.style, {
      position: 'absolute',
      display: 'none',
      pointerEvents: 'none',
      background: 'var(--card)',
      color: 'var(--text)',
      border: '1px solid var(--border)',
      borderRadius: '10px',
      padding: '0.6rem 0.75rem',
      fontSize: '0.75rem',
      lineHeight: '1.5',
      boxShadow: '0 12px 30px -12px rgba(0,0,0,0.35)',
      zIndex: '100'
    });
    canvas.parentNode.appendChild(tip);
  }
  canvas.addEventListener('mousemove', e => {
    const rect = canvas.getBoundingClientRect();
    const mx = e.clientX - rect.left;
    const point = getPoints().find(p => Math.abs(p.x - mx) < 30);
    if (!point) {
      tip.style.display = 'none';
      return;
    }
    tip.innerHTML = format(point.item);
    tip.style.display = 'block';
    const tw = tip.offsetWidth || 180;
    tip.style.left = `${Math.max(4, Math.min(point.x + 12, rect.width - tw - 4))}px`;
    tip.style.top = `${Math.max(8, Math.min(point.y - 80, rect.height - 110))}px`;
  });
  canvas.addEventListener('mouseleave', () => {
    tip.style.display = 'none';
  });
}

function formatMulti(h) {
  const lines = [`<strong>${h.date}</strong>`];
  if (seriesVisibility.weight) lines.push(`⚖️ Weight: ${h.weight || '—'} kg`);
  if (seriesVisibility.weightTarget && profileData.ideal_weight) lines.push(`🎯 Goal: ${profileData.ideal_weight} kg`);
  if (seriesVisibility.calories) lines.push(`🔥 Calories: ${(Number(h.calories) || 0).toLocaleString()} kcal`);
  if (seriesVisibility.caloriesTarget) lines.push(`🎯 Target: ${(Number(h.caloriesTarget) || 0).toLocaleString()} kcal`);
  if (h.netCalories != null) lines.push(`⚡ Net: ${Number(h.netCalories).toLocaleString()} kcal`);
  return lines.join('<br>');
}

function formatAdherence(h) {
  const lines = [`<strong>${h.date}</strong>`];
  const add = (label, key, targetKey, unit) => {
    if (!adherenceVisibility[key]) return;
    const v = Number(h[key]) || 0;
    const goal = Number(h[targetKey]) || 0;
    lines.push(`${label}: ${v > 0 && goal > 0 ? `${v}${unit} / ${goal}${unit} (${Math.round((v / goal) * 100)}%)` : 'not logged'}`);
  };
  add('🥩 Protein', 'protein', 'proteinTarget', 'g');
  add('💧 Water', 'water', 'waterTarget', 'L');
  add('👟 Steps', 'steps', 'stepsGoal', '');
  return lines.join('<br>');
}

function initTheme() {
  const t = localStorage.getItem('theme') || 'light';
  document.documentElement.setAttribute('data-theme', t);
  updateThemeButton(t);
}

function toggleTheme() {
  const n = document.documentElement.getAttribute('data-theme') === 'light' ? 'dark' : 'light';
  document.documentElement.setAttribute('data-theme', n);
  localStorage.setItem('theme', n);
  updateThemeButton(n);
  renderMultiChart();
  renderAdherenceChart();
}

function updateThemeButton(t) {
  const btn = document.getElementById('theme-toggle-btn');
  if (btn) btn.innerHTML = t === 'dark' ? '☀️ Light' : '🌙 Dark';
}

document.addEventListener('DOMContentLoaded', () => {
  initTheme();
  loadData();
  attachTooltip('multiChart', () => chartPointCache, formatMulti);
  attachTooltip('adherenceChart', () => adherencePointCache, formatAdherence);
});

window.addEventListener('resize', () => {
  renderMultiChart();
  renderAdherenceChart();
});
