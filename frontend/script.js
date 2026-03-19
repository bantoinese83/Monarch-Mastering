/* 
  Monarch Mastering AI — Engine v7.0 (Core Logic & UI Bridge)
*/

// Canvas roundRect for older WebKit
(function polyfillRoundRect() {
  if (typeof CanvasRenderingContext2D === 'undefined') return;
  if (CanvasRenderingContext2D.prototype.roundRect) return;
  CanvasRenderingContext2D.prototype.roundRect = function (x, y, w, h, r) {
    const rad = Math.min(r, w / 2, h / 2);
    this.beginPath();
    this.moveTo(x + rad, y);
    this.arcTo(x + w, y, x + w, y + h, rad);
    this.arcTo(x + w, y + h, x, y + h, rad);
    this.arcTo(x, y + h, x, y, rad);
    this.arcTo(x, y, x + w, y, rad);
    this.closePath();
  };
})();

// ── TOAST (user-facing messages) ──
const toastEl = document.getElementById('toast');
let toastTimer = null;

function showToast(message, isError = false) {
  if (!toastEl) return;
  toastEl.textContent = message;
  toastEl.classList.toggle('toast--error', Boolean(isError));
  toastEl.hidden = false;
  if (toastTimer) clearTimeout(toastTimer);
  toastTimer = setTimeout(() => {
    toastEl.hidden = true;
  }, 5200);
}

function formatApiDetail(detail) {
  if (typeof detail === 'string') return detail;
  if (Array.isArray(detail)) {
    return detail
      .map((item) => (item && typeof item.msg === 'string' ? item.msg : null))
      .filter(Boolean)
      .join(' ') || 'Something went wrong. Please try again.';
  }
  return 'Something went wrong. Please try again.';
}

// ── CONNECTION ──
const connectionDot = document.getElementById('connection-dot');
const connectionLabel = document.getElementById('connection-label');

async function checkServerHealth() {
  if (!connectionDot || !connectionLabel) return;
  try {
    const res = await fetch('/api/health', { method: 'GET' });
    if (!res.ok) throw new Error('bad status');
    connectionDot.classList.remove('connection-dot--warn');
    connectionDot.classList.add('connection-dot--ok');
    connectionLabel.textContent = 'Engine online';
  } catch {
    connectionDot.classList.remove('connection-dot--ok');
    connectionDot.classList.add('connection-dot--warn');
    connectionLabel.textContent = 'Can’t reach server';
  }
}

// ── ANALYZER SYSTEM ──
const analyzerBars = document.getElementById('analyzerBars');
const numSpecBars = 48;
const specBarRefs = [];
if (analyzerBars) {
  for (let i = 0; i < numSpecBars; i++) {
    const b = document.createElement('div');
    b.className = 'analyzer-bar';
    analyzerBars.appendChild(b);
    specBarRefs.push(b);
  }
}

// ── AUDIO ──
const audioOrig = new Audio();
const audioMast = new Audio();
let isPlaying = false;
let activeMode = 'original'; // 'original' or 'mastered'

const audioCtx = new (window.AudioContext || window.webkitAudioContext)();
let originalPeaks = null;
let masteredPeaks = null;

// ── DRAW WAVEFORM ──
async function getPeaks(audioData, bars) {
  if (audioCtx.state === 'suspended') await audioCtx.resume();
  const buffer = await audioCtx.decodeAudioData(audioData.slice(0));
  const channelData = buffer.getChannelData(0);
  const numBars = bars || 200;
  const step = Math.floor(channelData.length / numBars);
  const peaks = [];
  for (let i = 0; i < numBars; i++) {
    let max = 0;
    const start = i * step;
    for (let j = 0; j < step; j++) {
      const val = Math.abs(channelData[start+j]);
      if (val > max) max = val;
    }
    peaks.push(max);
  }
  return peaks;
}

function drawWaveform(canvas, style = 'original', progress = 0) {
  const ctx = canvas.getContext('2d');
  const dpr = window.devicePixelRatio || 1;
  canvas.width = canvas.offsetWidth * dpr;
  canvas.height = canvas.offsetHeight * dpr;
  const W = canvas.width;
  const H = canvas.height;
  ctx.scale(dpr, dpr);

  const w = canvas.offsetWidth;
  const h = canvas.offsetHeight;
  const peaks = style === 'original' ? originalPeaks : masteredPeaks;
  if (!peaks) return;

  ctx.clearRect(0, 0, w, h);
  const barW = 3;
  const gap = 3;
  const cx = h / 2;

  peaks.forEach((p, i) => {
    const x = i * (barW + gap);
    if (x > w) return;
    const barH = Math.max(2, p * h * 0.9);
    
    const isPlayed = (x / w) <= progress;

    if (isPlayed) {
      ctx.fillStyle = style === 'mastered' ? '#C5A059' : '#ffffff';
    } else {
      ctx.fillStyle = style === 'mastered' ? 'rgba(197, 160, 89, 0.15)' : 'rgba(255, 255, 255, 0.05)';
    }

    // Better rounding for hardware look
    ctx.beginPath();
    ctx.roundRect(x, cx - barH/2, barW, barH, 2);
    ctx.fill();
  });

  // Playhead line
  if (isPlaying && progress > 0) {
    const px = progress * w;
    ctx.strokeStyle = '#C5A059';
    ctx.lineWidth = 1;
    ctx.beginPath();
    ctx.moveTo(px, 0);
    ctx.lineTo(px, h);
    ctx.stroke();
  }
}

// ── STATE & DOM ──
let file = null;
let currentStage = -1;
let isProcessing = false;
let currentDownloadUrl = null;
let currentTaskId = null;
let originalObjectUrl = null;

const dropZone = document.getElementById('dropZone');
const fileInput = document.getElementById('fileInput');
const fileBar = document.getElementById('fileBar');
const fileName = document.getElementById('fileName');
const fileSize = document.getElementById('fileSize');
const removeFile = document.getElementById('removeFile');
const masterBtn = document.getElementById('masterBtn');
const resetBtn = document.getElementById('resetBtn');
const progressSection = document.getElementById('progressSection');
const progressFill = document.getElementById('progressFill');
const progressStatus = document.getElementById('progress-status');
const progressPct = document.getElementById('progress-pct');
const stageItems = document.querySelectorAll('.stage-item');
const waveWrap = document.getElementById('waveWrap');
const waveOrig = document.getElementById('waveOriginal');
const waveMast = document.getElementById('waveMastered');
const resultPanel = document.getElementById('resultPanel');
const playOrigBtn = document.getElementById('playOrigBtn');
const playMasterBtn = document.getElementById('playMasterBtn');
const dlWavBtn = document.getElementById('dlWAV');
const dlMp3Btn = document.getElementById('dlMP3');

function formatBytes(b) {
  if (b < 1024*1024) return (b/1024).toFixed(0) + ' KB';
  return (b/1024/1024).toFixed(1) + ' MB';
}

async function setFile(f) {
  file = f;
  fileName.textContent = f.name.toUpperCase();
  fileSize.textContent = formatBytes(f.size) + ' · Ready to master';
  fileBar.classList.add('visible');
  dropZone.style.display = 'none';
  masterBtn.disabled = false;
  
  waveWrap.classList.add('visible');
  
  if (originalObjectUrl) {
    URL.revokeObjectURL(originalObjectUrl);
    originalObjectUrl = null;
  }
  originalObjectUrl = URL.createObjectURL(f);
  audioOrig.src = originalObjectUrl;
  
  const arrayBuffer = await f.arrayBuffer();
  requestAnimationFrame(async () => {
    let bars = Math.floor(waveOrig.offsetWidth / 6);
    originalPeaks = await getPeaks(arrayBuffer, bars);
    drawWaveform(waveOrig, 'original');
  });
}

function clearFile() {
  file = null;
  fileBar.classList.remove('visible');
  dropZone.style.display = '';
  masterBtn.disabled = true;
  fileInput.value = '';
  waveWrap.classList.remove('visible');
  if (originalObjectUrl) {
    URL.revokeObjectURL(originalObjectUrl);
    originalObjectUrl = null;
  }
}

fileInput.addEventListener('change', e => { if (e.target.files[0]) setFile(e.target.files[0]); });
removeFile.addEventListener('click', clearFile);

dropZone.addEventListener('dragover', e => { e.preventDefault(); dropZone.classList.add('dragover'); });
dropZone.addEventListener('dragleave', () => dropZone.classList.remove('dragover'));
dropZone.addEventListener('drop', e => {
  e.preventDefault();
  dropZone.classList.remove('dragover');
  const f = e.dataTransfer.files[0];
  if (f) setFile(f);
});

// ── MASTERING CORE ──
async function startMastering() {
  if (!file || isProcessing) return;
  isProcessing = true;
  masterBtn.disabled = true;
  progressSection.classList.add('visible');
  progressFill.style.width = '0%';
  currentStage = -1;

  const formData = new FormData();
  formData.append('file', file);

  try {
    const res = await fetch('/api/master', { method: 'POST', body: formData });
    let data;
    try {
      data = await res.json();
    } catch {
      showToast('The server sent an unexpected response. Try again.', true);
      resetAll();
      return;
    }
    if (!res.ok) {
      showToast(formatApiDetail(data.detail), true);
      resetAll();
      return;
    }
    if (!data.task_id) {
      showToast('We couldn’t start mastering. Please try again.', true);
      resetAll();
      return;
    }
    currentTaskId = data.task_id;
    pollStatus(data.task_id);
  } catch (err) {
    console.error(err);
    showToast('We can’t reach the server. Check your connection and try again.', true);
    resetAll();
  }
}

async function pollStatus(tid) {
  let res;
  try {
    res = await fetch(`/api/status/${tid}`);
  } catch (e) {
    console.error(e);
    showToast('Lost connection while mastering. Check your network.', true);
    resetAll();
    return;
  }

  let data;
  try {
    data = await res.json();
  } catch {
    showToast('Received an invalid response from the server.', true);
    resetAll();
    return;
  }

  if (!res.ok) {
    showToast(formatApiDetail(data.detail), true);
    resetAll();
    return;
  }

  if (data.status === 'processing') {
    currentStage++;
    updateProgressUI();
    setTimeout(() => pollStatus(tid), 1500);
  } else if (data.status === 'completed') {
    finishMastering(data);
  } else if (data.status === 'error') {
    showToast(data.error ? `Processing stopped: ${data.error}` : 'Processing stopped. Try another file.', true);
    resetAll();
  } else {
    setTimeout(() => pollStatus(tid), 1000);
  }
}

function updateProgressUI() {
  const stages = [
    "STAGE 01: THERMIONIC WARMTH",
    "STAGE 02: DYNAMIC SPECTRAL EQ",
    "STAGE 03: IMAGING & M/S TOPOLOGY",
    "STAGE 04: TRANS-COHERENT GLUE",
    "STAGE 05: HARMONIC EXCITATION",
    "STAGE 06: TRANSIENT CLIPPING",
    "STAGE 07: TRUE-PEAK LIMITING"
  ];
  
  if (currentStage >= 0 && currentStage < stages.length) {
    const pct = Math.floor(((currentStage + 1) / stages.length) * 100);
    progressFill.style.width = pct + '%';
    progressPct.textContent = pct + '%';
    progressStatus.textContent = '// ' + stages[currentStage];
    
    const stageEl = document.getElementById(`stage-${currentStage}`);
    if (stageEl) {
      stageEl.classList.add('active');
      if (currentStage > 0) {
        const prev = document.getElementById(`stage-${currentStage - 1}`);
        if (prev) {
          prev.classList.remove('active');
          prev.classList.add('done');
        }
      }
    }
  }
}

async function finishMastering(data) {
  isProcessing = false;
  currentTaskId = data.id || currentTaskId;
  progressFill.style.width = '100%';
  progressPct.textContent = '100%';
  progressStatus.textContent = '// SIGNAL CHAIN COMPLETE';
  
  const lastStage = document.getElementById('stage-6');
  if (lastStage) {
    lastStage.classList.remove('active');
    lastStage.classList.add('done');
  }

  if (originalObjectUrl) {
    URL.revokeObjectURL(originalObjectUrl);
    originalObjectUrl = null;
  }
  audioOrig.src = data.original_url;
  audioMast.src = data.download_url;
  currentDownloadUrl = data.download_url;

  const masterSection = document.getElementById('master-wave-section');
  if (masterSection) masterSection.hidden = false;

  try {
    const resp = await fetch(currentDownloadUrl);
    if (!resp.ok) throw new Error('download failed');
    const arrayBuffer = await resp.arrayBuffer();

    requestAnimationFrame(async () => {
      const bars = Math.floor(waveMast.offsetWidth / 6);
      masteredPeaks = await getPeaks(arrayBuffer, bars);
      resultPanel.classList.add('visible');
      drawWaveform(waveMast, 'mastered');
      resultPanel.scrollIntoView({ behavior: 'smooth' });
    });
  } catch (e) {
    console.error(e);
    showToast('Master is ready, but the preview could not load. You can still export.', true);
    resultPanel.classList.add('visible');
    resultPanel.scrollIntoView({ behavior: 'smooth' });
  }

  const stats = data.stats;
  const lufsEl = document.getElementById('statLUFS');
  const peakEl = document.getElementById('statPeak');
  const drEl = document.getElementById('statDR');
  const widthEl = document.getElementById('statWidth');
  if (stats && lufsEl && peakEl && drEl && widthEl) {
    lufsEl.innerHTML = stats.lufs + '<span class="stat-unit">LUFS</span>';
    peakEl.innerHTML = stats.peak_db + '<span class="stat-unit">dBTP</span>';
    drEl.innerHTML = stats.dr + '<span class="stat-unit">DR</span>';
    widthEl.innerHTML = stats.stereo_width + '<span class="stat-unit">%</span>';
  } else if (lufsEl && peakEl && drEl && widthEl) {
    lufsEl.innerHTML = '—<span class="stat-unit">LUFS</span>';
    peakEl.innerHTML = '—<span class="stat-unit">dBTP</span>';
    drEl.innerHTML = '—<span class="stat-unit">DR</span>';
    widthEl.innerHTML = '—<span class="stat-unit">%</span>';
  }

  const id = data.id || currentTaskId;
  const specOrig = document.getElementById('specOrig');
  const specMaster = document.getElementById('specMaster');
  if (id && specOrig && specMaster) {
    specOrig.src = `/api/spectrogram/${id}/orig`;
    specMaster.src = `/api/spectrogram/${id}/master`;
  }

  showToast('Mastering finished. Compare below or export.');
}

// ── PLAYBACK CONTROLS ──
function togglePlay() {
  const currentAudio = activeMode === 'original' ? audioOrig : audioMast;
  if (!currentAudio.src || currentAudio.src === window.location.href) return; // Prevent playing empty src
  
  if (isPlaying) {
    currentAudio.pause();
    isPlaying = false;
    updateControlIcons();
  } else {
    // Resume context if needed
    if (audioCtx.state === 'suspended') audioCtx.resume();
    
    currentAudio.play().then(() => {
      isPlaying = true;
      updateControlIcons();
      requestAnimationFrame(updatePlaybackAnimation);
    }).catch(err => {
      console.warn('Playback blocked or failed:', err);
      isPlaying = false;
      updateControlIcons();
    });
  }
}

function updateControlIcons() {
  const playIcon = '<svg width="20" height="20" viewBox="0 0 24 24" fill="currentColor"><path d="M5 3l14 9-14 9V3z"/></svg>';
  const pauseIcon = '<svg width="20" height="20" viewBox="0 0 24 24" fill="currentColor"><path d="M6 19h4V5H6v14zm8-14v14h4V5h-4z"/></svg>';

  playOrigBtn.querySelector('svg').outerHTML = (activeMode === 'original' && isPlaying) ? pauseIcon : playIcon;
  playMasterBtn.querySelector('svg').outerHTML = (activeMode === 'mastered' && isPlaying) ? pauseIcon : playIcon;
}

function updatePlaybackAnimation() {
  if (!isPlaying) return;
  const currentAudio = activeMode === 'original' ? audioOrig : audioMast;
  
  const duration = currentAudio.duration || 0;
  const currentTime = currentAudio.currentTime || 0;
  const progress = duration > 0 ? (currentTime / duration) : 0;
  
  drawWaveform(waveOrig, 'original', activeMode === 'original' ? progress : 0);
  drawWaveform(waveMast, 'mastered', activeMode === 'mastered' ? progress : 0);
  
  // Real-time Analyzer simulation
  specBarRefs.forEach(bar => {
    const h = 5 + Math.random() * 80;
    bar.style.height = h + '%';
    bar.style.opacity = 0.2 + (h/100);
  });

  if (isPlaying) requestAnimationFrame(updatePlaybackAnimation);
}

function switchMode(mode, forcePlay = true) {
  const wasPlaying = isPlaying;
  // Sync time before switching
  const oldTime = (activeMode === 'original' ? audioOrig : audioMast).currentTime || 0;

  // Pause current
  if (isPlaying) togglePlay();
  
  activeMode = mode;
  playOrigBtn.classList.toggle('active', mode === 'original');
  playMasterBtn.classList.toggle('active', mode === 'mastered');
  updateControlIcons();

  const newAudio = activeMode === 'original' ? audioOrig : audioMast;
  newAudio.currentTime = oldTime;
  
  if (forcePlay || wasPlaying) {
    if (!isPlaying) togglePlay();
  }
}

playOrigBtn.addEventListener('click', () => {
  if (audioCtx.state === 'suspended') audioCtx.resume();
  if (activeMode === 'original') {
    togglePlay();
  } else {
    switchMode('original', true);
  }
});

playMasterBtn.addEventListener('click', () => {
  if (audioCtx.state === 'suspended') audioCtx.resume();
  if (activeMode === 'mastered') {
    togglePlay();
  } else {
    switchMode('mastered', true);
  }
});

// Canvas clicks for seeking
[waveOrig, waveMast].forEach(cvs => {
  cvs.addEventListener('click', e => {
    const rect = cvs.getBoundingClientRect();
    const x = e.clientX - rect.left;
    const progress = x / rect.width;
    const currentAudio = activeMode === 'original' ? audioOrig : audioMast;
    currentAudio.currentTime = progress * currentAudio.duration;
    if (!isPlaying) togglePlay();
  });
});

masterBtn.addEventListener('click', startMastering);
resetBtn.addEventListener('click', resetAll);

dlWavBtn.addEventListener('click', () => {
  if (!currentDownloadUrl) {
    showToast('Nothing to download yet.', true);
    return;
  }
  window.location.assign(currentDownloadUrl);
});

dlMp3Btn.addEventListener('click', () => {
  if (!currentTaskId) {
    showToast('Nothing to download yet.', true);
    return;
  }
  window.location.assign(`/api/export/mp3/${currentTaskId}`);
});

function resetAll() {
  audioOrig.pause();
  audioOrig.src = '';
  audioMast.pause();
  audioMast.src = '';
  isPlaying = false;
  activeMode = 'original';

  clearFile();
  progressSection.classList.remove('visible');
  resultPanel.classList.remove('visible');
  const masterSection = document.getElementById('master-wave-section');
  if (masterSection) masterSection.hidden = true;

  currentStage = -1;
  isProcessing = false;
  currentDownloadUrl = null;
  currentTaskId = null;
  originalPeaks = null;
  masteredPeaks = null;

  stageItems.forEach(item => item.classList.remove('active', 'done'));
  playOrigBtn.classList.add('active');
  playMasterBtn.classList.remove('active');
  updateControlIcons();

  const so = document.getElementById('specOrig');
  const sm = document.getElementById('specMaster');
  if (so) so.removeAttribute('src');
  if (sm) sm.removeAttribute('src');
}

if (document.readyState === 'loading') {
  document.addEventListener('DOMContentLoaded', checkServerHealth);
} else {
  checkServerHealth();
}
