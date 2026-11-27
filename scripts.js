// Static display data & dynamic markdown bridge for FitTrack
const timeframesData = {
  today: {
    label: 'Today',
    calories: { today: 1760, goal: 2200, remaining: 440 },
    protein: { today: 135, goal: 140, unit: 'g' },
    carbs: { today: 180, goal: 220, unit: 'g' },
    fat: { today: 55, goal: 70, unit: 'g' },
    steps: { today: 8423, goal: 10000, remaining: 1577 },
    workouts: [
      { id: 1, date: '2026-11-27', type: 'Running', duration: 30, calories: 350 }
    ]
  },
  thisWeek: {
    label: 'This Week (Avg)',
    calories: { today: 1910, goal: 2200, remaining: 290 },
    protein: { today: 138, goal: 140, unit: 'g' },
    carbs: { today: 195, goal: 220, unit: 'g' },
    fat: { today: 58, goal: 70, unit: 'g' },
    steps: { today: 9230, goal: 10000, remaining: 770 },
    workouts: [
      { id: 1, date: '2026-11-27', type: 'Running', duration: 30, calories: 350 },
      { id: 2, date: '2026-11-26', type: 'Weight Training', duration: 45, calories: 400 }
    ]
  },
  thisMonth: {
    label: 'This Month (Avg)',
    calories: { today: 1950, goal: 2200, remaining: 250 },
    protein: { today: 134, goal: 140, unit: 'g' },
    carbs: { today: 202, goal: 220, unit: 'g' },
    fat: { today: 60, goal: 70, unit: 'g' },
    steps: { today: 8800, goal: 10000, remaining: 1200 },
    workouts: [
      { id: 1, date: '2026-11-27', type: 'Running', duration: 30, calories: 350 },
      { id: 2, date: '2026-11-20', type: 'Swimming', duration: 45, calories: 420 }
    ]
  },
  allTime: {
    label: 'All Time (Avg)',
    calories: { today: 1980, goal: 2200, remaining: 220 },
    protein: { today: 130, goal: 140, unit: 'g' },
    carbs: { today: 210, goal: 220, unit: 'g' },
    fat: { today: 62, goal: 70, unit: 'g' },
    steps: { today: 8500, goal: 10000, remaining: 1500 },
    workouts: [
      { id: 1, date: '2026-11-27', type: 'Running', duration: 30, calories: 350 },
      { id: 2, date: '2026-11-20', type: 'Swimming', duration: 45, calories: 420 }
    ]
  }
};

let masterGraphHistory = [];
let activeData = timeframesData.today;
let activeGraphData = [];

const seriesVisibility = {
  weight: true,
  weightTarget: true,
  calories: true,
  caloriesTarget: true,
  protein: true,
  proteinTarget: true
};

let chartPointCache = [];

// Fetch data.json dynamically generated from markdown files
async function loadMarkdownData() {
  try {
    const res = await fetch('data.json');
    if (res.ok) {
      const data = await res.json();
      if (data && data.length > 0) {
        masterGraphHistory = data;
        activeGraphData = data;
      }
    }
  } catch (e) {
    console.warn('Could not load data.json, falling back to default history', e);
  }
  
  if (masterGraphHistory.length === 0) {
    masterGraphHistory = [
      { date: '2026-11-27', weight: 73.5, calories: 1760, caloriesTarget: 2200, protein: 135, proteinTarget: 140 }
    ];
    activeGraphData = masterGraphHistory;
  }
  
  renderMultiChart();
}

function setGlobalTimeframe(tfKey, btn) {
  if (timeframesData[tfKey]) {
    activeData = timeframesData[tfKey];
  } else {
    activeData = timeframesData.today;
  }
  
  document.getElementById('start-date').value = '';
  document.getElementById('end-date').value = '';
  
  document.querySelectorAll('.time-tab').forEach(b => b.classList.remove('active'));
  if (btn) btn.classList.add('active');
  
  if (tfKey === 'today') {
    activeGraphData = masterGraphHistory.slice(-1);
  } else if (tfKey === 'thisWeek') {
    activeGraphData = masterGraphHistory.slice(-7);
  } else if (tfKey === 'thisMonth') {
    activeGraphData = masterGraphHistory.filter(e => e.date >= '2026-11-01');
  } else {
    activeGraphData = masterGraphHistory;
  }
  
  document.querySelectorAll('.tf-label').forEach(el => el.textContent = activeData.label);
  
  renderCalories();
  renderMacros();
  renderSteps();
  renderWorkouts();
  renderMultiChart();
}

function applyCustomRange() {
  const startVal = document.getElementById('start-date').value;
  const endVal = document.getElementById('end-date').value;
  
  if (!startVal || !endVal) return;
  
  document.querySelectorAll('.time-tab').forEach(b => b.classList.remove('active'));
  
  activeGraphData = masterGraphHistory.filter(e => e.date >= startVal && e.date <= endVal);
  renderMultiChart();
}

function toggleSeries(seriesKey, visible) {
  seriesVisibility[seriesKey] = visible;
  const label = document.getElementById(`toggle-${seriesKey}`);
  if (label) {
    if (visible) label.classList.add('active');
    else label.classList.remove('active');
  }
  renderMultiChart();
}

function renderCalories() {
  const c = activeData.calories;
  document.getElementById('calories-today').textContent = c.today.toLocaleString();
  document.getElementById('calories-goal').textContent = c.goal.toLocaleString();
  document.getElementById('calories-remaining').textContent = c.remaining.toLocaleString();
}

function renderMacros() {
  const macros = ['protein', 'carbs', 'fat'];
  macros.forEach(macro => {
    const data = activeData[macro];
    const todayEl = document.getElementById(`${macro}-today`);
    const goalEl = document.getElementById(`${macro}-goal`);
    const fillEl = document.getElementById(`${macro}-fill`);
    
    if (todayEl) todayEl.textContent = data.today + data.unit;
    if (goalEl) goalEl.textContent = data.goal + data.unit;
    
    if (fillEl) {
      const pct = Math.min(Math.round((data.today / data.goal) * 100), 100);
      fillEl.style.width = `${pct}%`;
    }
  });
}

function renderMultiChart() {
  const canvas = document.getElementById('multiChart');
  if (!canvas) return;
  const ctx = canvas.getContext('2d');
  
  const dpr = window.devicePixelRatio || 1;
  const rect = canvas.getBoundingClientRect();
  
  canvas.width = rect.width * dpr;
  canvas.height = 320 * dpr;
  ctx.scale(dpr, dpr);
  
  const width = rect.width;
  const height = 320;
  
  ctx.clearRect(0, 0, width, height);
  
  const history = activeGraphData;
  const goalWeight = 70.0;
  
  if (!history || history.length === 0) {
    ctx.fillStyle = getComputedStyle(document.documentElement).getPropertyValue('--muted').trim();
    ctx.font = '14px system-ui';
    ctx.textAlign = 'center';
    ctx.fillText('No data entries found in selected range', width / 2, height / 2);
    chartPointCache = [];
    return;
  }
  
  const paddingLeft = 60;
  const paddingRight = 60;
  const paddingTop = 30;
  const paddingBottom = 45;
  const chartWidth = width - paddingLeft - paddingRight;
  const chartHeight = height - paddingTop - paddingBottom;
  
  const primaryColor = getComputedStyle(document.documentElement).getPropertyValue('--primary').trim();
  const mutedColor = getComputedStyle(document.documentElement).getPropertyValue('--muted').trim();
  const borderColor = getComputedStyle(document.documentElement).getPropertyValue('--border').trim();
  const cardColor = getComputedStyle(document.documentElement).getPropertyValue('--card').trim();
  
  const calAchievedColor = '#f59e0b';     
  const calTargetColor = '#fbbf24';       
  const proteinAchievedColor = '#3b82f6'; 
  const proteinTargetColor = '#93c5fd';   
  
  const minCal = 1400; const maxCal = 2500;
  const minW = 65; const maxW = 80;
  const minP = 100; const maxP = 180;
  
  // Grid Lines & Y Axis Labels
  ctx.strokeStyle = borderColor;
  ctx.lineWidth = 1;
  const stepsY = 4;
  for (let i = 0; i <= stepsY; i++) {
    const y = paddingTop + chartHeight - (i / stepsY) * chartHeight;
    ctx.beginPath();
    ctx.moveTo(paddingLeft, y);
    ctx.lineTo(width - paddingRight, y);
    ctx.stroke();
    
    if (seriesVisibility.weight || seriesVisibility.weightTarget) {
      const valW = minW + ((maxW - minW) / stepsY) * i;
      ctx.fillStyle = primaryColor;
      ctx.font = '11px system-ui';
      ctx.textAlign = 'right';
      ctx.fillText(valW.toFixed(1) + 'kg', paddingLeft - 8, y + 4);
    }
    
    if (seriesVisibility.calories || seriesVisibility.caloriesTarget) {
      const valCal = minCal + ((maxCal - minCal) / stepsY) * i;
      ctx.fillStyle = calAchievedColor;
      ctx.font = '11px system-ui';
      ctx.textAlign = 'left';
      ctx.fillText(Math.round(valCal) + 'kcal', width - paddingRight + 8, y + 4);
    }
  }
  
  // 1. Protein Target Line
  if (seriesVisibility.proteinTarget) {
    ctx.strokeStyle = proteinTargetColor;
    ctx.lineWidth = 1.5;
    ctx.setLineDash([3, 3]);
    ctx.beginPath();
    history.forEach((h, i) => {
      const x = paddingLeft + (history.length === 1 ? chartWidth / 2 : (i / (history.length - 1)) * chartWidth);
      const y = paddingTop + chartHeight - ((h.proteinTarget - minP) / (maxP - minP)) * chartHeight;
      if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
    });
    ctx.stroke();
  }
  
  // 2. Protein Achieved Line
  if (seriesVisibility.protein) {
    ctx.strokeStyle = proteinAchievedColor;
    ctx.lineWidth = 2.5;
    ctx.setLineDash([]);
    ctx.beginPath();
    history.forEach((h, i) => {
      const x = paddingLeft + (history.length === 1 ? chartWidth / 2 : (i / (history.length - 1)) * chartWidth);
      const y = paddingTop + chartHeight - ((h.protein - minP) / (maxP - minP)) * chartHeight;
      if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
    });
    ctx.stroke();
  }
  
  // 3. Calories Target Line
  if (seriesVisibility.caloriesTarget) {
    ctx.strokeStyle = calTargetColor;
    ctx.lineWidth = 1.5;
    ctx.setLineDash([4, 4]);
    ctx.beginPath();
    history.forEach((h, i) => {
      const x = paddingLeft + (history.length === 1 ? chartWidth / 2 : (i / (history.length - 1)) * chartWidth);
      const y = paddingTop + chartHeight - ((h.caloriesTarget - minCal) / (maxCal - minCal)) * chartHeight;
      if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
    });
    ctx.stroke();
  }
  
  // 4. Calories Achieved Line
  if (seriesVisibility.calories) {
    ctx.strokeStyle = calAchievedColor;
    ctx.lineWidth = 2.5;
    ctx.setLineDash([]);
    ctx.beginPath();
    history.forEach((h, i) => {
      const x = paddingLeft + (history.length === 1 ? chartWidth / 2 : (i / (history.length - 1)) * chartWidth);
      const y = paddingTop + chartHeight - ((h.calories - minCal) / (maxCal - minCal)) * chartHeight;
      if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
    });
    ctx.stroke();
  }
  
  // 5. Weight Goal Line
  if (seriesVisibility.weightTarget) {
    const goalY = paddingTop + chartHeight - ((goalWeight - minW) / (maxW - minW)) * chartHeight;
    ctx.setLineDash([5, 5]);
    ctx.strokeStyle = '#ef4444';
    ctx.lineWidth = 1.5;
    ctx.beginPath();
    ctx.moveTo(paddingLeft, goalY);
    ctx.lineTo(width - paddingRight, goalY);
    ctx.stroke();
    ctx.setLineDash([]);
  }
  
  // 6. Weight Line & Points
  chartPointCache = [];
  history.forEach((h, i) => {
    const x = paddingLeft + (history.length === 1 ? chartWidth / 2 : (i / (history.length - 1)) * chartWidth);
    const y = paddingTop + chartHeight - ((h.weight - minW) / (maxW - minW)) * chartHeight;
    chartPointCache.push({ x, y, item: h });
  });

  if (seriesVisibility.weight) {
    ctx.strokeStyle = primaryColor;
    ctx.lineWidth = 3;
    ctx.lineCap = 'round';
    ctx.lineJoin = 'round';
    ctx.beginPath();
    
    chartPointCache.forEach((p, i) => {
      if (i === 0) ctx.moveTo(p.x, p.y); else ctx.lineTo(p.x, p.y);
    });
    ctx.stroke();
    
    chartPointCache.forEach(p => {
      ctx.fillStyle = cardColor;
      ctx.strokeStyle = primaryColor;
      ctx.lineWidth = 3;
      ctx.beginPath();
      ctx.arc(p.x, p.y, 5, 0, Math.PI * 2);
      ctx.fill();
      ctx.stroke();
    });
  }
  
  // X-Axis Date Labels
  chartPointCache.forEach(p => {
    ctx.fillStyle = mutedColor;
    ctx.font = '10px system-ui';
    ctx.textAlign = 'center';
    ctx.fillText(p.item.date, p.x, paddingTop + chartHeight + 20);
  });
}

function setupTooltip() {
  const canvas = document.getElementById('multiChart');
  if (!canvas) return;
  
  let tooltip = document.getElementById('chart-tooltip');
  if (!tooltip) {
    tooltip = document.createElement('div');
    tooltip.id = 'chart-tooltip';
    tooltip.style.position = 'absolute';
    tooltip.style.display = 'none';
    tooltip.style.pointerEvents = 'none';
    tooltip.style.background = 'var(--card)';
    tooltip.style.color = 'var(--text)';
    tooltip.style.border = '1px solid var(--border)';
    tooltip.style.borderRadius = '8px';
    tooltip.style.padding = '0.5rem 0.75rem';
    tooltip.style.fontSize = '0.75rem';
    tooltip.style.boxShadow = '0 4px 12px rgba(0,0,0,0.15)';
    tooltip.style.zIndex = '100';
    canvas.parentNode.appendChild(tooltip);
  }
  
  canvas.addEventListener('mousemove', (e) => {
    const rect = canvas.getBoundingClientRect();
    const mouseX = e.clientX - rect.left;
    
    const activePoint = chartPointCache.find(p => Math.abs(p.x - mouseX) < 30);
    
    if (activePoint) {
      const h = activePoint.item;
      tooltip.style.display = 'block';
      tooltip.style.left = `${activePoint.x}px`;
      tooltip.style.top = `${activePoint.y - 95}px`;
      
      let lines = [`<strong>${h.date}</strong>`];
      if (seriesVisibility.weight) lines.push(`🟢 Weight: ${h.weight} kg`);
      if (seriesVisibility.weightTarget) lines.push(`🔴 Weight Goal: 70.0 kg`);
      if (seriesVisibility.calories) lines.push(`🟠 Cal Achieved: ${h.calories} kcal`);
      if (seriesVisibility.caloriesTarget) lines.push(`🟡 Cal Target: ${h.caloriesTarget} kcal`);
      if (seriesVisibility.protein) lines.push(`🔵 Protein Achieved: ${h.protein} g`);
      if (seriesVisibility.proteinTarget) lines.push(`💠 Protein Target: ${h.proteinTarget} g`);
      
      tooltip.innerHTML = lines.join('<br/>');
    } else {
      tooltip.style.display = 'none';
    }
  });
  
  canvas.addEventListener('mouseleave', () => {
    tooltip.style.display = 'none';
  });
}

function renderSteps() {
  const s = activeData.steps;
  document.getElementById('steps-today').textContent = s.today.toLocaleString();
  document.getElementById('steps-goal').textContent = s.goal.toLocaleString();
  document.getElementById('steps-remaining').textContent = s.remaining.toLocaleString();
}

function renderWorkouts() {
  const workouts = activeData.workouts;
  const listContainer = document.getElementById('workout-list');
  
  if (workouts.length === 0) {
    listContainer.innerHTML = '<p class="empty-state">No workouts logged for this timeframe.</p>';
    return;
  }
  
  let html = '';
  workouts.forEach(w => {
    const date = new Date(w.date).toLocaleDateString();
    html += `
      <div class="workout-item">
        <span><strong>${w.type}</strong> <span style="color: var(--muted); font-size: 0.8rem;">(${date})</span></span>
        <span>${w.duration} min • ${w.calories} cal</span>
      </div>
    `;
  });
  
  listContainer.innerHTML = html;
}

function initTheme() {
  const savedTheme = localStorage.getItem('theme') || 'light';
  document.documentElement.setAttribute('data-theme', savedTheme);
  updateThemeButton(savedTheme);
}

function toggleTheme() {
  const current = document.documentElement.getAttribute('data-theme') || 'light';
  const next = current === 'light' ? 'dark' : 'light';
  document.documentElement.setAttribute('data-theme', next);
  localStorage.setItem('theme', next);
  updateThemeButton(next);
  renderMultiChart();
}

function updateThemeButton(theme) {
  const btn = document.getElementById('theme-toggle-btn');
  if (btn) {
    btn.innerHTML = theme === 'dark' 
      ? '<svg width="16" height="16" viewBox="0 0 24 24" fill="currentColor"><path d="M12 3v1m0 16v1m9-9h-1M4 12H3m15.364 6.364l-.707-.707M6.343 6.343l-.707-.707m12.728 0l-.707.707M6.343 17.657l-.707.707M16 12a4 4 0 11-8 0 4 4 0 018 0z"/></svg> Light Mode'
      : '<svg width="16" height="16" viewBox="0 0 24 24" fill="currentColor"><path d="M21 12.79A9 9 0 1111.21 3 7 7 0 0021 12.79z"/></svg> Dark Mode';
  }
}

document.addEventListener('DOMContentLoaded', () => {
  initTheme();
  renderCalories();
  renderMacros();
  loadMarkdownData();
  setupTooltip();
  renderSteps();
  renderWorkouts();
});

window.addEventListener('resize', () => {
  renderMultiChart();
});